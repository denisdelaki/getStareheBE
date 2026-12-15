"""Catalog query selectors (read-only queries)."""

from typing import cast
from uuid import UUID

from django.db.models import QuerySet

from catalog.models import Experience, Room, RoomType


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


def list_published_experiences(
    tenant_id: UUID | str,
    category: str | None = None,
) -> QuerySet[Experience]:
    """Retrieves published experiences for the active tenant, optionally filtered by category."""
    qs = Experience.objects.defer("images").filter(
        tenant_id=tenant_id,
        is_published=True,
    )
    if category and category.strip().lower() not in ["all services", "all", ""]:
        qs = qs.filter(category__iexact=category.strip())
    return qs.order_by("sort_order", "-created_at")


def get_published_experience_by_slug(
    tenant_id: UUID | str,
    slug_or_id: str,
) -> Experience | None:
    """Retrieves a single published experience by slug (or UUID fallback) for active tenant."""
    exp = Experience.objects.defer("images").filter(
        tenant_id=tenant_id,
        slug=slug_or_id,
        is_published=True,
    ).first()
    if exp:
        return cast(Experience, exp)

    try:
        fallback = Experience.objects.defer("images").filter(
            tenant_id=tenant_id,
            id=slug_or_id,
            is_published=True,
        ).first()
        return cast(Experience, fallback) if fallback else None
    except Exception:
        return None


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
