"""Catalog mutation services (business logic and transactions)."""

from datetime import datetime
from hashlib import sha256
from typing import Any, cast
from uuid import UUID

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from catalog.models import Experience, ExperienceBooking, Room, RoomType
from catalog.selectors import experience_bookings, list_published_experiences
from core.audit.services import record_audit_event
from core.errors.catalog import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    ValidationError,
)


@transaction.atomic
def request_experience(
    tenant_id: UUID, member_id: UUID, experience_id: UUID, starts_at: datetime
) -> ExperienceBooking:
    if starts_at <= timezone.now():
        raise ValidationError("Choose a future date and time.")
    experience = (
        list_published_experiences(tenant_id).select_for_update().filter(pk=experience_id).first()
    )
    if not experience:
        raise NotFoundError("Experience not found.")
    booking, created = ExperienceBooking.objects.exclude(status="cancelled").get_or_create(
        tenant_id=tenant_id, member_id=member_id, experience=experience, starts_at=starts_at
    )
    if not created:
        raise ConflictError("You already requested this experience at that time.")
    return booking


@transaction.atomic
def change_experience_booking(
    tenant_id: UUID, actor_id: UUID, booking_id: UUID, status: str
) -> ExperienceBooking:
    booking = (
        experience_bookings(tenant_id).select_for_update(of=("self",)).filter(pk=booking_id).first()
    )
    if not booking:
        raise NotFoundError("Booking not found.")
    allowed = {"requested": {"confirmed", "cancelled"}, "confirmed": {"completed", "cancelled"}}
    if status not in allowed.get(booking.status, set()):
        raise InvalidStateTransitionError("This booking has changed. Refresh the bookings list.")
    if status == "completed":
        now = timezone.now()
        if now < booking.starts_at:
            raise InvalidStateTransitionError("The scheduled visit has not started yet.")
        booking.completed_at = now
    previous = booking.status
    booking.status = status
    booking.version += 1
    booking.save(update_fields=["status", "completed_at", "version", "updated_at"])
    record_audit_event(
        action="experience.booking.status_changed",
        tenant_id=str(tenant_id),
        user_id=str(actor_id),
        resource_type="ExperienceBooking",
        resource_id=str(booking.id),
        changes={"status": [previous, status]},
    )
    return booking


@transaction.atomic
def review_experience(
    tenant_id: UUID, member_id: UUID, booking_id: UUID, rating: int, comment: str
) -> ExperienceBooking:
    booking = (
        experience_bookings(tenant_id)
        .select_for_update(of=("self",))
        .filter(
            pk=booking_id,
            member_id=member_id,
            experience__is_published=True,
            experience__status="published",
        )
        .first()
    )
    if not booking:
        raise NotFoundError("Booking not found.")
    if booking.status != "completed" or not booking.completed_at:
        raise InvalidStateTransitionError("The property must mark this visit complete first.")
    booking.rating = rating
    booking.comment = comment
    booking.reviewed_at = timezone.now()
    booking.version += 1
    booking.save(update_fields=["rating", "comment", "reviewed_at", "version", "updated_at"])
    return booking


def create_room_type(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> RoomType:
    """Creates a new RoomType record within a tenant scope."""
    with transaction.atomic():
        name = data["name"]
        slug = data.get("slug")
        if not slug:
            if RoomType.objects.filter(tenant_id=tenant_id, name__iexact=name).exists():
                raise ConflictError("A room type with this name already exists at this property.")
            slug = slugify(name) or f"room-{sha256(name.casefold().encode()).hexdigest()[:16]}"
        room, created = RoomType.objects.get_or_create(
            tenant_id=tenant_id,
            slug=slug,
            defaults={
                "name": name,
                "description": data.get("description", ""),
                "base_occupancy": data.get("base_occupancy", 2),
                "max_occupancy": data.get("max_occupancy", 2),
                "base_price_minor": data["base_price_minor"],
                "currency": data.get("currency", "KES"),
                "amenities": data.get("amenities", []),
                "images": data.get("images", []),
                "is_published": data.get("is_published", True),
            },
        )
        if not created:
            raise ConflictError("A similar room type already exists. Choose a different name.")
        record_audit_event(
            tenant_id=str(tenant_id),
            action="catalog.room_type.created",
            user_id=actor_id,
            resource_type="RoomType",
            resource_id=str(room.id),
            changes={"slug": room.slug, "name": room.name},
        )
        return cast(RoomType, room)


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


def create_room(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> Room:
    """Creates a physical Room unit in tenant inventory."""
    with transaction.atomic():
        room = cast(
            Room,
            Room.objects.create(
                tenant_id=tenant_id,
                room_type_id=data["room_type_id"],
                room_number=data["room_number"],
                floor=data.get("floor", ""),
                status=data.get("status", "available"),
                notes=data.get("notes", ""),
                images=data.get("images", []),
            ),
        )
        record_audit_event(
            tenant_id=str(tenant_id),
            action="catalog.room.created",
            user_id=actor_id,
            resource_type="Room",
            resource_id=str(room.id),
            changes={"room_number": room.room_number, "status": room.status},
        )
        return room


def update_room(
    room: Room,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> Room:
    """Updates an existing physical Room unit (details, status, images) with version increment."""
    with transaction.atomic():
        room_number = data.get("room_number")
        if (
            room_number
            and room_number != room.room_number
            and Room.objects.filter(
                tenant_id=room.tenant_id, room_number=room_number
            )
            .exclude(pk=room.pk)
            .exists()
        ):
            raise ConflictError(
                f"Room number '{room_number}' already exists at this property."
            )

        fields = [
            "room_type_id",
            "room_number",
            "floor",
            "status",
            "notes",
            "images",
        ]
        for field in fields:
            if field in data:
                setattr(room, field, data[field])

        room.version += 1
        room.save()
        room.refresh_from_db()

        record_audit_event(
            tenant_id=str(room.tenant_id),
            action="catalog.room.updated",
            user_id=actor_id,
            resource_type="Room",
            resource_id=str(room.id),
            changes={
                "room_number": room.room_number,
                "status": room.status,
                "version": room.version,
            },
        )
        return room


def update_room_status(
    room: Room,
    new_status: str,
    notes: str | None = None,
    actor_id: str | None = None,
) -> Room:
    """Transitions housekeeping / operational status of a room unit."""
    old_status = room.status
    with transaction.atomic():
        room.status = new_status
        if notes is not None:
            room.notes = notes
        room.version += 1
        room.save(update_fields=["status", "notes", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(room.tenant_id),
            action="catalog.room.status_updated",
            user_id=actor_id,
            resource_type="Room",
            resource_id=str(room.id),
            changes={"old_status": old_status, "new_status": new_status, "version": room.version},
        )
        return room


def create_service(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> Experience:
    """Creates a new service / experience offering in tenant catalog."""
    with transaction.atomic():
        status = data.get("status", "draft")
        is_published = data.get("is_published", status == "published")
        if is_published and status == "draft":
            status = "published"

        experience = cast(
            Experience,
            Experience.objects.create(
                tenant_id=tenant_id,
                name=data["name"],
                slug=data["slug"],
                category=data.get("category", "Experiences"),
                tag=data.get("tag", ""),
                headline=data.get("headline", ""),
                description=data.get("description", ""),
                full_description=data.get("full_description", ""),
                duration=data.get("duration", ""),
                base_price_minor=data.get("base_price_minor", 0),
                currency=data.get("currency", "KES"),
                price_display=data.get("price_display", ""),
                image_url=data.get("image_url", ""),
                image_alt=data.get("image_alt", ""),
                images=data.get("images", []),
                inclusions=data.get("inclusions", []),
                schedule=data.get("schedule", ""),
                location=data.get("location", ""),
                status=status,
                is_published=is_published,
                sort_order=data.get("sort_order", 0),
            ),
        )

        record_audit_event(
            tenant_id=str(tenant_id),
            action="catalog.service.created",
            user_id=actor_id,
            resource_type="Experience",
            resource_id=str(experience.id),
            changes={"slug": experience.slug, "name": experience.name, "status": experience.status},
        )
        return experience


def publish_service(
    experience: Experience,
    publish: bool = True,
    actor_id: str | None = None,
) -> Experience:
    """Toggles or sets the published status of an experience / service offering."""
    with transaction.atomic():
        old_status = experience.status
        experience.is_published = publish
        experience.status = "published" if publish else "draft"
        experience.version += 1
        experience.save(update_fields=["is_published", "status", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(experience.tenant_id),
            action="catalog.service.published",
            user_id=actor_id,
            resource_type="Experience",
            resource_id=str(experience.id),
            changes={
                "old_status": old_status,
                "new_status": experience.status,
                "is_published": experience.is_published,
                "version": experience.version,
            },
        )
        return experience
