"""Catalog mutation services (business logic and transactions)."""

from typing import Any, cast
from uuid import UUID

from django.db import transaction

from catalog.models import RoomType
from core.audit.services import record_audit_event


def create_room_type(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> RoomType:
    """Creates a new RoomType record within a tenant scope."""
    with transaction.atomic():
        room = cast(
            RoomType,
            RoomType.objects.create(
                tenant_id=tenant_id,
                name=data["name"],
                slug=data["slug"],
                description=data.get("description", ""),
                base_occupancy=data.get("base_occupancy", 2),
                max_occupancy=data.get("max_occupancy", 2),
                base_price_minor=data["base_price_minor"],
                currency=data.get("currency", "KES"),
                amenities=data.get("amenities", []),
                images=data.get("images", []),
                is_published=data.get("is_published", True),
            ),
        )
        record_audit_event(
            tenant_id=str(tenant_id),
            action="catalog.room_type.created",
            user_id=actor_id,
            resource_type="RoomType",
            resource_id=str(room.id),
            changes={"slug": room.slug, "name": room.name},
        )
        return room


def update_room_type(
    room_type: RoomType,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> RoomType:
    """Updates an existing RoomType with optimistic concurrency increment."""
    with transaction.atomic():
        fields = [
            "name",
            "description",
            "base_occupancy",
            "max_occupancy",
            "base_price_minor",
            "currency",
            "amenities",
            "images",
            "is_published",
        ]
        for field in fields:
            if field in data:
                setattr(room_type, field, data[field])

        room_type.version += 1
        room_type.save()

        record_audit_event(
            tenant_id=str(room_type.tenant_id),
            action="catalog.room_type.updated",
            user_id=actor_id,
            resource_type="RoomType",
            resource_id=str(room_type.id),
            changes={"version": room_type.version},
        )
        return room_type
