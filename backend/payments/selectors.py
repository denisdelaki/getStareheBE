"""Payments query selectors (read-only queries)."""

from typing import cast
from uuid import UUID

from payments.models import PaymentGatewayAccount, PaymentTransaction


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
