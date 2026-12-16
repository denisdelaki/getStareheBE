"""Catalog domain models: RoomType and Room for hospitality lodging."""

from django.conf import settings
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

    def __str__(self) -> str:
        return f"{self.name} ({self.slug})"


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
    images = models.JSONField(default=list, blank=True)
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


class Experience(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Curated experience, retreat activity, or service item:
    - Tenant-isolated and protected by PostgreSQL RLS.
    - Concurrent updates checked via optimistic versioning (ETag / If-Match).
    - Price stored in minor currency units (base_price_minor).
    - Status: draft, published, archived.
    """

    STATUS_CHOICES = (
        ("draft", "Draft"),
        ("published", "Published"),
        ("archived", "Archived"),
    )

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    category = models.CharField(max_length=100, default="Experiences", db_index=True)
    tag = models.CharField(max_length=50, blank=True, default="")
    headline = models.CharField(max_length=255, blank=True, default="")
    description = models.TextField(blank=True, default="")
    full_description = models.TextField(blank=True, default="")
    duration = models.CharField(max_length=100, blank=True, default="")
    base_price_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="KES")
    price_display = models.CharField(max_length=100, blank=True, default="")
    image_url = models.CharField(max_length=500, blank=True, default="")
    image_alt = models.CharField(max_length=255, blank=True, default="")
    images = models.JSONField(default=list, blank=True)
    inclusions = models.JSONField(default=list, blank=True)
    schedule = models.CharField(max_length=255, blank=True, default="")
    location = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
        db_index=True,
    )
    is_published = models.BooleanField(default=False, db_index=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "catalog_experiences"
        ordering = ["sort_order", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "slug"],
                name="unique_tenant_experience_slug",
            )
        ]
        indexes = [
            models.Index(fields=["tenant_id", "is_published", "category"]),
            models.Index(fields=["tenant_id", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.slug})"


class ExperienceBooking(TenantOwnedModel):
    class Status(models.TextChoices):
        REQUESTED = "requested"
        CONFIRMED = "confirmed"
        COMPLETED = "completed"
        CANCELLED = "cancelled"

    experience = models.ForeignKey(Experience, on_delete=models.PROTECT)
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    starts_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.REQUESTED)
    completed_at = models.DateTimeField(null=True)
    rating = models.PositiveSmallIntegerField(null=True)
    comment = models.CharField(max_length=1500, blank=True, default="")
    reviewed_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "catalog_experience_bookings"
        indexes = [
            models.Index(fields=["tenant_id", "status", "starts_at"]),
            models.Index(fields=["tenant_id", "member", "-created_at"]),
            models.Index(fields=["tenant_id", "experience", "-reviewed_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "member", "experience", "starts_at"],
                condition=~models.Q(status="cancelled"),
                name="unique_active_experience_request",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(rating__isnull=True, reviewed_at__isnull=True, comment="")
                    | (
                        models.Q(
                            status="completed",
                            completed_at__isnull=False,
                            reviewed_at__isnull=False,
                            rating__isnull=False,
                            rating__range=(1, 5),
                        )
                        & ~models.Q(comment="")
                    )
                ),
                name="experience_reviews_require_completion",
            ),
        ]
