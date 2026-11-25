"""Catalog query selectors (read-only queries)."""

from uuid import UUID

from django.db.models import QuerySet

from catalog.models import RoomType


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
