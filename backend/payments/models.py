"""Payments domain models: PaymentGatewayAccount and PaymentTransaction."""

from django.db import models

from core.concurrency.optimistic import ConcurrentUpdateMixin
from core.tenancy.models import TenantOwnedModel


class PaymentGatewayAccount(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Tenant-owned payment gateway credentials and configurations:
    - Supports direct per-tenant credentials (e.g. M-Pesa Till/Paybill, custom Stripe keys)
      and platform-managed accounts (Phase 0 D5).
    """

    PROVIDER_CHOICES = (
        ("mpesa", "M-Pesa (Daraja)"),
        ("stripe", "Stripe"),
        ("paypal", "PayPal"),
    )

    MODE_CHOICES = (
        ("direct", "Direct Credentials"),
        ("platform_managed", "Platform Managed"),
    )

    provider = models.CharField(max_length=50, choices=PROVIDER_CHOICES, db_index=True)
    mode = models.CharField(max_length=30, choices=MODE_CHOICES, default="direct")
    status = models.CharField(max_length=20, default="active", db_index=True)
    is_default = models.BooleanField(default=True)
    credentials = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_gateway_accounts"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "provider", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.provider} ({self.mode}) - Tenant {self.tenant_id}"


class PaymentTransaction(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Ledger record of payment transactions:
    - Tracks booking and dining order checkout intents.
    - Updated via asynchronous webhooks (Daraja STK callback, Stripe webhook).
    """

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("succeeded", "Succeeded"),
        ("failed", "Failed"),
        ("cancelled", "Cancelled"),
        ("refunded", "Refunded"),
    )

    reference = models.CharField(max_length=100, db_index=True)
    booking_id = models.UUIDField(null=True, blank=True, db_index=True)
    order_id = models.UUIDField(null=True, blank=True, db_index=True)
    amount_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="KES")
    gateway = models.CharField(max_length=50, default="mpesa")
    payment_method = models.CharField(max_length=50, default="mpesa_stk")
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="pending",
        db_index=True,
    )
    gateway_reference = models.CharField(max_length=255, blank=True, default="", db_index=True)
    phone_number = models.CharField(max_length=50, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    idempotency_key = models.CharField(max_length=255, blank=True, default="", db_index=True)
    failure_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_transactions"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "reference"],
                name="unique_tenant_payment_ref",
            )
        ]
        indexes = [
            models.Index(fields=["tenant_id", "status"]),
            models.Index(fields=["gateway_reference"]),
            models.Index(fields=["booking_id"]),
            models.Index(fields=["order_id"]),
        ]

    def __str__(self) -> str:
        return f"Payment {self.reference} ({self.status}) - {self.currency} {self.amount_minor}"
