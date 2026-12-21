"""Payments query selectors (read-only queries)."""

from typing import Any, cast
from uuid import UUID

from django.apps import apps
from django.db.models import Count, Q, QuerySet, Sum

from payments.models import PaymentGatewayAccount, PaymentTransaction

_STATUS_FILTER_MAP: dict[str, list[str]] = {
    "paid": ["succeeded"],
    "succeeded": ["succeeded"],
    "pending": ["pending"],
    "refunded": ["refunded"],
    "failed": ["failed", "cancelled"],
    "cancelled": ["cancelled"],
}

_METHOD_LABELS: dict[str, str] = {
    "mpesa": "M-Pesa",
    "mpesa_stk": "M-Pesa",
    "card": "Card",
    "stripe": "Card",
    "visa": "Visa",
    "mastercard": "Mastercard",
    "paypal": "PayPal",
    "apple_pay": "Apple Pay",
    "room_charge": "Room Charge",
    "cash": "Cash",
}


def get_payment_by_id(
    tenant_id: UUID | str,
    payment_id: UUID | str,
) -> PaymentTransaction | None:
    """Retrieves payment transaction by UUID scoped to tenant."""
    tx = PaymentTransaction.objects.filter(
        tenant_id=tenant_id,
        id=payment_id,
    ).first()
    return cast(PaymentTransaction | None, tx)


def get_payment_by_reference(
    tenant_id: UUID | str,
    reference: str,
) -> PaymentTransaction | None:
    """Retrieves payment transaction by public reference within tenant scope."""
    tx = PaymentTransaction.objects.filter(
        tenant_id=tenant_id,
        reference=reference,
    ).first()
    return cast(PaymentTransaction | None, tx)


def get_payment_by_gateway_ref(gateway_reference: str) -> PaymentTransaction | None:
    """Unscoped lookup by gateway reference for asynchronous webhooks."""
    tx = PaymentTransaction.unscoped.filter(
        gateway_reference=gateway_reference,
    ).first()
    return cast(PaymentTransaction | None, tx)


def get_active_gateway_account(
    tenant_id: UUID | str,
    provider: str,
) -> PaymentGatewayAccount | None:
    """Retrieves active gateway account configuration for tenant."""
    gw = PaymentGatewayAccount.objects.filter(
        tenant_id=tenant_id,
        provider=provider,
        status="active",
    ).first()
    return cast(PaymentGatewayAccount | None, gw)


def list_admin_payments(
    tenant_id: UUID | str,
    status_filter: str | None = None,
    search: str | None = None,
) -> QuerySet[PaymentTransaction]:
    """Lists payment transactions strictly scoped to a single tenant."""
    qs = PaymentTransaction.objects.filter(tenant_id=tenant_id).order_by("-created_at")

    if status_filter and status_filter.strip().lower() not in ("", "all"):
        mapped = _STATUS_FILTER_MAP.get(status_filter.strip().lower())
        if mapped:
            qs = qs.filter(status__in=mapped)
        else:
            qs = qs.filter(status=status_filter.strip().lower())

    if search and search.strip():
        q = search.strip()
        qs = qs.filter(
            Q(reference__icontains=q)
            | Q(gateway_reference__icontains=q)
            | Q(phone_number__icontains=q)
            | Q(payment_method__icontains=q)
            | Q(gateway__icontains=q)
        )

    return cast(QuerySet[PaymentTransaction], qs)


def get_admin_payments_summary(tenant_id: UUID | str) -> dict[str, Any]:
    """Computes live tenant-scoped payment KPI aggregates directly from the database."""
    base_qs = PaymentTransaction.objects.filter(tenant_id=tenant_id)
    agg = base_qs.aggregate(
        total_count=Count("id"),
        collected_minor=Sum("amount_minor", filter=Q(status="succeeded")),
        succeeded_count=Count("id", filter=Q(status="succeeded")),
        pending_minor=Sum("amount_minor", filter=Q(status="pending")),
        pending_count=Count("id", filter=Q(status="pending")),
        refunded_minor=Sum("amount_minor", filter=Q(status="refunded")),
        refunded_count=Count("id", filter=Q(status="refunded")),
        failed_count=Count("id", filter=Q(status__in=["failed", "cancelled"])),
    )

    total_count = int(agg.get("total_count") or 0)
    succeeded_count = int(agg.get("succeeded_count") or 0)
    refunded_count = int(agg.get("refunded_count") or 0)
    failed_count = int(agg.get("failed_count") or 0)
    settled_attempts = succeeded_count + refunded_count + failed_count
    success_rate = (
        round(((succeeded_count + refunded_count) / settled_attempts) * 100.0, 1)
        if settled_attempts > 0
        else 0.0
    )

    first_currency = base_qs.values_list("currency", flat=True).first() or "KES"

    return {
        "currency": first_currency,
        "collectedMinor": int(agg.get("collected_minor") or 0),
        "succeededCount": succeeded_count,
        "pendingMinor": int(agg.get("pending_minor") or 0),
        "pendingCount": int(agg.get("pending_count") or 0),
        "refundedMinor": int(agg.get("refunded_minor") or 0),
        "refundedCount": refunded_count,
        "failedCount": failed_count,
        "totalCount": total_count,
        "successRate": success_rate,
    }


def enrich_payments_for_admin(
    tenant_id: UUID | str,
    transactions: list[PaymentTransaction],
) -> list[dict[str, Any]]:
    """
    Enriches tenant PaymentTransaction rows with guest names and descriptions
    from linked tenant-scoped Bookings and DiningOrders without N+1 queries.
    """
    booking_ids = [tx.booking_id for tx in transactions if tx.booking_id]
    order_ids = [tx.order_id for tx in transactions if tx.order_id]

    bookings_by_id: dict[UUID, Any] = {}
    if booking_ids:
        Booking = apps.get_model("booking", "Booking")
        for b in Booking.unscoped.filter(tenant_id=tenant_id, id__in=booking_ids):
            bookings_by_id[b.id] = b

    orders_by_id: dict[UUID, Any] = {}
    if order_ids:
        DiningOrder = apps.get_model("dining", "DiningOrder")
        for o in DiningOrder.unscoped.filter(tenant_id=tenant_id, id__in=order_ids):
            orders_by_id[o.id] = o

    enriched: list[dict[str, Any]] = []
    for tx in transactions:
        meta = tx.metadata if isinstance(tx.metadata, dict) else {}
        booking = bookings_by_id.get(tx.booking_id) if tx.booking_id else None
        order = orders_by_id.get(tx.order_id) if tx.order_id else None

        guest_name = str(meta.get("guestName") or "").strip()
        if not guest_name and booking is not None:
            guest_name = f"{booking.guest_first_name} {booking.guest_last_name}".strip()
        if not guest_name and order is not None:
            guest_name = str(order.customer_name or "").strip()
        if not guest_name and tx.phone_number:
            guest_name = tx.phone_number
        if not guest_name:
            guest_name = "Guest"

        description = str(meta.get("refundReason") or meta.get("description") or "").strip()
        if not description and booking is not None:
            description = f"{booking.room_title} · {booking.reference}"
        elif not description and order is not None:
            fulfillment_label = str(order.fulfillment or "dining").replace("_", " ").title()
            description = f"Dining {order.sequential_id} ({fulfillment_label})"
        elif not description:
            ref_hint = meta.get("bookingReference") or meta.get("orderReference") or ""
            description = (
                f"Payment {ref_hint}".strip() if ref_hint else f"{tx.gateway.upper()} payment"
            )

        raw_method = (tx.payment_method or tx.gateway or "").lower()
        method_label = (
            _METHOD_LABELS.get(raw_method)
            or _METHOD_LABELS.get((tx.gateway or "").lower())
            or (tx.payment_method or tx.gateway or "Payment").replace("_", " ").title()
        )

        display_status_map = {
            "succeeded": "Paid",
            "pending": "Pending",
            "refunded": "Refunded",
            "failed": "Failed",
            "cancelled": "Failed",
        }
        display_status = display_status_map.get(tx.status, "Pending")

        enriched.append(
            {
                "id": str(tx.id),
                "reference": tx.reference,
                "tenantId": str(tx.tenant_id),
                "guestName": guest_name,
                "description": description,
                "gateway": tx.gateway,
                "paymentMethod": tx.payment_method,
                "method": method_label,
                "methodDisplay": method_label,
                "amountMinor": int(tx.amount_minor),
                "amount": round(tx.amount_minor / 100, 2),
                "currency": tx.currency,
                "status": tx.status,
                "displayStatus": display_status,
                "bookingId": str(tx.booking_id) if tx.booking_id else None,
                "orderId": str(tx.order_id) if tx.order_id else None,
                "gatewayReference": tx.gateway_reference,
                "phoneNumber": tx.phone_number,
                "failureReason": tx.failure_reason,
                "refundReason": str(meta.get("refundReason") or ""),
                "createdAt": tx.created_at.isoformat(),
                "updatedAt": tx.updated_at.isoformat(),
                "version": tx.version,
            }
        )

    return enriched
