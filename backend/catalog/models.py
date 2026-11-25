"""Catalog domain models: RoomType for hospitality lodging."""

from django.db import models

from core.concurrency.optimistic import ConcurrentUpdateMixin
from core.tenancy.models import TenantOwnedModel


class RoomType(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Hotel Room Type catalog definition:
    - Tenant-isolated and protected by PostgreSQL RLS.
    - Concurrent updates checked via optimistic versioning (ETag / If-Match).
    - Base price stored in minor currency units (cents/cents equivalent).
    """

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    description = models.TextField(blank=True, default="")
    base_occupancy = models.PositiveIntegerField(default=2)
    max_occupancy = models.PositiveIntegerField(default=2)
    base_price_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="KES")
    amenities = models.JSONField(default=list, blank=True)
    images = models.JSONField(default=list, blank=True)
    is_published = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "catalog_room_types"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "slug"],
                name="unique_tenant_room_slug",
            )
        ]
        indexes = [
            models.Index(fields=["tenant_id", "is_published", "-created_at"]),
        ]


class Room(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Physical Room Unit inventory item:
    - Associated with a RoomType.
    - Tracked by room_number (e.g. '101', 'Penthouse A').
    - Status: available, occupied, cleaning, maintenance, out_of_order.
    - Optimistic concurrency control via version & ETag.
    """

    STATUS_CHOICES = (
        ("available", "Available"),
        ("occupied", "Occupied"),
        ("cleaning", "Cleaning"),
        ("maintenance", "Maintenance"),
        ("out_of_order", "Out of Order"),
    )

    room_type = models.ForeignKey(
        RoomType,
        on_delete=models.PROTECT,
        related_name="rooms",
        db_index=True,
    )
    room_number = models.CharField(max_length=50)
    floor = models.CharField(max_length=50, blank=True, default="")
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="available",
        db_index=True,
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "catalog_rooms"
        ordering = ["room_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "room_number"],
                name="unique_tenant_room_number",
            )
        ]
        indexes = [
            models.Index(fields=["tenant_id", "status"]),
        ]

class Room(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Physical Room Unit inventory item:
    - Associated with a RoomType.
    - Tracked by room_number (e.g. '101', 'Penthouse A').
    - Status: available, occupied, cleaning, maintenance, out_of_order.
    - Optimistic concurrency control via version & ETag.
    """

    STATUS_CHOICES = (
        ("available", "Available"),
        ("occupied", "Occupied"),
        ("cleaning", "Cleaning"),
        ("maintenance", "Maintenance"),
        ("out_of_order", "Out of Order"),
    )

    room_type = models.ForeignKey(
        RoomType,
        on_delete=models.PROTECT,
        related_name="rooms",
        db_index=True,
    )
    room_number = models.CharField(max_length=50)
    floor = models.CharField(max_length=50, blank=True, default="")
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="available",
        db_index=True,
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "catalog_rooms"
        ordering = ["room_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "room_number"],
                name="unique_tenant_room_number",
            )
        ]
        indexes = [
            models.Index(fields=["tenant_id", "status"]),
        ]

    def __str__(self) -> str:
        return f"Room {self.room_number} ({self.status})"
