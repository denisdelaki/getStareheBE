"""Payments mutation services (business logic and transaction lifecycles)."""

from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID, uuid4

from django.apps import apps
from django.db import transaction

from core.audit.services import record_audit_event
from core.errors.catalog import NotFoundError, ValidationError
from payments.models import PaymentTransaction


def _get_booking_model() -> Any:
    return apps.get_model("booking", "Booking")


def _get_dining_order_model() -> Any:
    return apps.get_model("dining", "DiningOrder")


def initiate_payment(
    tenant_id: UUID | str,
    method: str = "mpesa",
    booking_id: UUID | str | None = None,
    order_id: UUID | str | None = None,
    phone_number: str = "",
    return_url: str = "",
    amount_minor: int | None = None,
    currency: str = "KES",
    metadata: dict[str, Any] | None = None,
    idempotency_key: str = "",
    actor_id: str | None = None,
) -> PaymentTransaction:
    """
    PUB-PAY-001: Initiates payment intent for booking or dining order.
    Generates tracking reference and gateway checkout reference.
    """
    if not booking_id and not order_id and amount_minor is None:
        raise ValidationError("Either bookingId, orderId, or explicit amountMinor is required.")

    computed_amount = amount_minor or 0
    tx_meta = dict(metadata or {})

    if booking_id:
        Booking = _get_booking_model()
        booking = Booking.unscoped.filter(tenant_id=tenant_id, id=booking_id).first()
        if not booking:
            raise NotFoundError(f"Booking '{booking_id}' not found.")
        computed_amount = booking.total_minor
        currency = booking.currency
        tx_meta["bookingReference"] = booking.reference

    if order_id:
        DiningOrder = _get_dining_order_model()
        order = DiningOrder.unscoped.filter(tenant_id=tenant_id, id=order_id).first()
        if not order:
            raise NotFoundError(f"Dining order '{order_id}' not found.")
        computed_amount = order.total_amount_minor
        currency = order.currency
        tx_meta["orderReference"] = order.order_number

    with transaction.atomic():
        ref = f"PAY-{uuid4().hex[:10].upper()}"
        gateway_name = "mpesa" if "mpesa" in method.lower() else "stripe"
        gateway_ref = (
            f"ws_CO_{uuid4().hex[:16]}" if gateway_name == "mpesa" else f"pi_{uuid4().hex[:20]}"
        )

        payment_tx = cast(
            PaymentTransaction,
            PaymentTransaction.objects.create(
                tenant_id=tenant_id,
                reference=ref,
                booking_id=booking_id,
                order_id=order_id,
                amount_minor=computed_amount,
                currency=currency,
                gateway=gateway_name,
                payment_method=method,
                status="pending",
                gateway_reference=gateway_ref,
                phone_number=phone_number,
                metadata=tx_meta,
                idempotency_key=idempotency_key,
            ),
        )

        record_audit_event(
            tenant_id=str(tenant_id),
            action="payments.transaction.initiated",
            user_id=actor_id,
            resource_type="PaymentTransaction",
            resource_id=str(payment_tx.id),
            changes={
                "reference": payment_tx.reference,
                "amount_minor": payment_tx.amount_minor,
                "gateway": payment_tx.gateway,
                "status": payment_tx.status,
            },
        )
        return payment_tx


def process_mpesa_callback(payload: dict[str, Any]) -> PaymentTransaction | None:
    """
    WH-PAY-001: Safaricom Daraja STK push callback processing.
    Updates transaction status and completes booking or dining order payment.
    """
    body = payload.get("Body", {})
    stk_callback = body.get("stkCallback", {})
    checkout_id = stk_callback.get("CheckoutRequestID")
    result_code = stk_callback.get("ResultCode", -1)
    result_desc = stk_callback.get("ResultDesc", "")

    if not checkout_id:
        return None

    tx = cast(
        PaymentTransaction | None,
        PaymentTransaction.unscoped.filter(gateway_reference=checkout_id).first(),
    )
    if not tx:
        return None

    with transaction.atomic():
        if result_code == 0:
            tx.status = "succeeded"
            tx.failure_reason = ""
            tx.version += 1
            tx.save(update_fields=["status", "failure_reason", "version", "updated_at"])

            # Transition booking hold to confirmed
            if tx.booking_id:
                Booking = _get_booking_model()
                booking = Booking.unscoped.filter(id=tx.booking_id).first()
                if booking and booking.status in ["pending_payment", "draft"]:
                    booking.status = "confirmed"
                    booking.version += 1
                    booking.save(update_fields=["status", "version", "updated_at"])

            # Transition dining order payment status
            if tx.order_id:
                DiningOrder = _get_dining_order_model()
                order = DiningOrder.unscoped.filter(id=tx.order_id).first()
                if order:
                    order.payment_status = "paid"
                    order.version += 1
                    order.save(update_fields=["payment_status", "version", "updated_at"])
        else:
            tx.status = "failed"
            tx.failure_reason = result_desc
            tx.version += 1
            tx.save(update_fields=["status", "failure_reason", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(tx.tenant_id),
            action="payments.transaction.webhook_processed",
            user_id=None,
            resource_type="PaymentTransaction",
            resource_id=str(tx.id),
            changes={"status": tx.status, "result_code": result_code, "source": "mpesa"},
        )
        return tx


def process_stripe_webhook(event: dict[str, Any]) -> PaymentTransaction | None:
    """
    WH-PAY-002: Inbound Stripe webhook event handling.
    """
    event_type = event.get("type", "")
    data_obj = event.get("data", {}).get("object", {})
    intent_id = data_obj.get("id")

    if not intent_id:
        return None

    tx = cast(
        PaymentTransaction | None,
        PaymentTransaction.unscoped.filter(gateway_reference=intent_id).first(),
    )
    if not tx:
        return None

    with transaction.atomic():
        if event_type == "payment_intent.succeeded":
            tx.status = "succeeded"
            tx.failure_reason = ""
            tx.version += 1
            tx.save(update_fields=["status", "failure_reason", "version", "updated_at"])

            if tx.booking_id:
                Booking = _get_booking_model()
                booking = Booking.unscoped.filter(id=tx.booking_id).first()
                if booking and booking.status in ["pending_payment", "draft"]:
                    booking.status = "confirmed"
                    booking.version += 1
                    booking.save(update_fields=["status", "version", "updated_at"])

            if tx.order_id:
                DiningOrder = _get_dining_order_model()
                order = DiningOrder.unscoped.filter(id=tx.order_id).first()
                if order:
                    order.payment_status = "paid"
                    order.version += 1
                    order.save(update_fields=["payment_status", "version", "updated_at"])
        elif event_type in ["payment_intent.payment_failed", "payment_intent.canceled"]:
            tx.status = "failed"
            err_msg = data_obj.get("last_payment_error", {}).get("message", "Payment failed")
            tx.failure_reason = err_msg
            tx.version += 1
            tx.save(update_fields=["status", "failure_reason", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(tx.tenant_id),
            action="payments.transaction.webhook_processed",
            user_id=None,
            resource_type="PaymentTransaction",
            resource_id=str(tx.id),
            changes={"status": tx.status, "event_type": event_type, "source": "stripe"},
        )
        return tx


def refund_payment(
    tenant_id: UUID | str,
    payment_id: UUID | str,
    reason: str,
    actor_id: str | None = None,
) -> PaymentTransaction:
    """
    ADM-PAY-002: Issues a tenant-scoped refund for a settled payment transaction.
    """
    clean_reason = (reason or "").strip()
    if not clean_reason:
        raise ValidationError("A refund reason is required.")

    tx = cast(
        PaymentTransaction | None,
        PaymentTransaction.objects.filter(tenant_id=tenant_id, id=payment_id).first(),
    )
    if not tx:
        raise NotFoundError(f"Payment transaction '{payment_id}' not found.")

    if tx.status == "refunded":
        raise ValidationError("This transaction has already been refunded.")
    if tx.status != "succeeded":
        raise ValidationError(
            f"Only settled (paid) transactions can be refunded (current status: '{tx.status}')."
        )

    with transaction.atomic():
        meta = dict(tx.metadata) if isinstance(tx.metadata, dict) else {}
        meta["refundReason"] = clean_reason
        meta["refundedAt"] = datetime.now(UTC).isoformat()
        if actor_id:
            meta["refundedBy"] = actor_id

        tx.status = "refunded"
        tx.metadata = meta
        tx.version += 1
        tx.save(update_fields=["status", "metadata", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(tenant_id),
            action="payments.transaction.refunded",
            user_id=actor_id,
            resource_type="PaymentTransaction",
            resource_id=str(tx.id),
            changes={
                "reference": tx.reference,
                "status": "refunded",
                "reason": clean_reason,
                "amount_minor": tx.amount_minor,
            },
        )
        return tx
