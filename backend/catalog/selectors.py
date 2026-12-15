"""Catalog query selectors (read-only queries)."""

from typing import Any, cast
from uuid import UUID

from django.db.models import Func, IntegerField, QuerySet
from django.db.models.fields.json import KeyTextTransform

from catalog.models import Experience, ExperienceBooking, Room, RoomType


def list_published_rooms(tenant_id: UUID | str) -> QuerySet[RoomType]:
    """Retrieves published room types for the active tenant."""
    return RoomType.objects.filter(
        tenant_id=tenant_id,
        is_published=True,
    ).order_by("-created_at")


def get_published_room_by_slug(tenant_id: UUID | str, slug: str) -> RoomType | None:
    """Retrieves a single published room type by slug for the active tenant."""
    return RoomType.objects.filter(
        tenant_id=tenant_id,
        slug=slug,
        is_published=True,
    ).first()


def list_admin_room_types(tenant_id: UUID | str) -> QuerySet[RoomType]:
    """Retrieves all room types (draft and published) for tenant staff administration."""
    return RoomType.objects.filter(
        tenant_id=tenant_id,
    ).order_by("-created_at")


def get_room_type_by_id(tenant_id: UUID | str, room_id: UUID | str) -> RoomType | None:
    """Retrieves room type by UUID."""
    return RoomType.objects.filter(
        tenant_id=tenant_id,
        id=room_id,
    ).first()


def list_admin_rooms(
    tenant_id: UUID | str,
    status_filter: str | None = None,
    room_type_id: UUID | str | None = None,
) -> QuerySet[Room]:
    """Retrieves room units with related room type for admin staff."""
    qs = Room.objects.select_related("room_type").filter(tenant_id=tenant_id)
    if status_filter:
        qs = qs.filter(status=status_filter)
    if room_type_id:
        qs = qs.filter(room_type_id=room_type_id)
    return qs.order_by("room_number")


def get_room_by_number(tenant_id: UUID | str, room_number: str) -> Room | None:
    """Retrieves single room unit by room number (or UUID) for active tenant."""
    # Try room number first
    room = (
        Room.objects.select_related("room_type")
        .filter(
            tenant_id=tenant_id,
            room_number=room_number,
        )
        .first()
    )
    if room:
        return cast(Room, room)
    # Fallback to UUID if parameter is an opaque UUID string
    try:
        fallback = (
            Room.objects.select_related("room_type")
            .filter(
                tenant_id=tenant_id,
                id=room_number,
            )
            .first()
        )
        return cast(Room, fallback) if fallback else None
    except Exception:
        return None


class ImageCount(Func):
    function = "JSON_ARRAY_LENGTH"
    output_field = IntegerField()

    def as_postgresql(
        self, compiler: Any, connection: Any, **extra_context: Any
    ) -> tuple[str, list[Any]]:
        return self.as_sql(compiler, connection, function="jsonb_array_length", **extra_context)


def list_published_experiences(
    tenant_id: UUID | str,
    category: str | None = None,
) -> QuerySet[Experience]:
    """Retrieves published experiences for the active tenant, optionally filtered by category."""
    qs = (
        Experience.objects.defer("images")
        .filter(tenant_id=tenant_id, is_published=True, status="published")
        .annotate(image_count=ImageCount("images"))
    )
    if category and category.strip().lower() not in ["all services", "all", ""]:
        qs = qs.filter(category__iexact=category.strip())
    return qs.order_by("sort_order", "-created_at")


def get_published_experience_by_slug(
    tenant_id: UUID | str,
    slug_or_id: str,
) -> Experience | None:
    """Retrieves a single published experience by slug (or UUID fallback) for active tenant."""
    published = list_published_experiences(tenant_id)
    exp = published.filter(slug=slug_or_id).first()
    if exp:
        return cast(Experience, exp)

    try:
        experience_id = UUID(slug_or_id)
    except ValueError:
        return None
    return published.filter(id=experience_id).first()


def published_photo(tenant_id: str, experience_id: UUID, index: int) -> str | None:
    return (
        list_published_experiences(tenant_id)
        .filter(id=experience_id, image_count__gt=index)
        .values_list(KeyTextTransform(str(index), "images"), flat=True)
        .first()
    )


def experience_bookings(tenant_id: UUID) -> QuerySet[ExperienceBooking]:
    return (
        ExperienceBooking.objects.filter(
            tenant_id=tenant_id, experience__tenant_id=tenant_id, member__tenant_id=tenant_id
        )
        .select_related("member", "experience")
        .defer("experience__images")
    )


def list_admin_services(
    tenant_id: UUID | str,
    category: str | None = None,
) -> QuerySet[Experience]:
    """Retrieves all service / experience offerings (draft and published) for tenant staff."""
    qs = Experience.objects.defer("images").filter(tenant_id=tenant_id)
    if category and category.strip().lower() not in ["all services", "all", ""]:
        qs = qs.filter(category__iexact=category.strip())
    return qs.order_by("sort_order", "-created_at")


def get_service_by_id(
    tenant_id: UUID | str,
    service_id: UUID | str,
) -> Experience | None:
    """Retrieves single service/experience offering by UUID for active tenant."""
    exp = Experience.objects.defer("images").filter(
        tenant_id=tenant_id,
        id=service_id,
    ).first()
    return cast(Experience, exp) if exp else None
