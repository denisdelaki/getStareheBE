"""Booking domain models."""

from django.conf import settings
from django.db import models

from core.concurrency.optimistic import ConcurrentUpdateMixin
from core.tenancy.models import TenantOwnedModel


class Booking(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Lodging stay reservation:
    - reference: Tenant-scoped sequential or custom booking code (e.g. 'SH-2026-0001').
    - access_token: Unguessable 128-bit URL-safe token protecting public guest access.
    - Two-phase reservation lifecycle: pending_payment (15-min hold) -> confirmed
      -> checked_in -> checked_out / cancelled.
    """

    STATUS_CHOICES = (
        ("pending_payment", "Pending Payment"),
        ("confirmed", "Confirmed"),
        ("checked_in", "Checked In"),
        ("checked_out", "Checked Out"),
        ("cancelled", "Cancelled"),
    )

    reference = models.CharField(max_length=50, db_index=True)
    access_token = models.CharField(max_length=64, db_index=True)
    room_type = models.ForeignKey(
        "catalog.RoomType",
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    assigned_room = models.ForeignKey(
        "catalog.Room",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="bookings",
    )
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    link_code_digest = models.CharField(max_length=64, null=True, unique=True, editable=False)
    link_code_expires_at = models.DateTimeField(null=True, editable=False)
    room_title = models.CharField(max_length=255)
    room_slug = models.CharField(max_length=255)

    check_in = models.DateField(db_index=True)
    check_out = models.DateField(db_index=True)
    nights = models.PositiveIntegerField(default=1)
    adults = models.PositiveIntegerField(default=1)
    children = models.PositiveIntegerField(default=0)

    guest_first_name = models.CharField(max_length=100)
    guest_last_name = models.CharField(max_length=100)
    guest_email = models.EmailField(db_index=True)
    guest_phone = models.CharField(max_length=50, blank=True, default="")
    special_requests = models.TextField(blank=True, default="")

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="pending_payment",
        db_index=True,
    )
    hold_expires_at = models.DateTimeField(null=True, blank=True)

    nightly_rate_minor = models.BigIntegerField(default=0)
    room_total_minor = models.BigIntegerField(default=0)
    add_ons_total_minor = models.BigIntegerField(default=0)
    subtotal_minor = models.BigIntegerField(default=0)
    tax_minor = models.BigIntegerField(default=0)
    total_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="KES")
    add_ons = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "reference"],
                name="unique_tenant_booking_reference",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "status", "check_in"]),
            models.Index(fields=["tenant_id", "access_token"]),
            models.Index(fields=["tenant_id", "check_in", "check_out"]),
        ]

    def __str__(self) -> str:
        return f"Booking {self.reference} [{self.room_title}: {self.status}]"
