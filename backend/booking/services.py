"""Booking domain mutation services (business logic and transactions)."""

import secrets
from datetime import date, datetime, timedelta
from typing import Any, cast
from uuid import UUID

from django.apps import apps
from django.db import transaction
from django.utils import timezone

from booking.models import Booking
from booking.selectors import check_room_availability
from core.audit.services import record_audit_event
from core.errors.catalog import (
    InvalidStateTransitionError,
    NotFoundError,
    RoomUnavailableError,
    ValidationError,
)
from core.outbox.services import enqueue_outbox_message


def _get_room_type_model() -> Any:
    return apps.get_model("catalog", "RoomType")


def _get_room_model() -> Any:
    return apps.get_model("catalog", "Room")


def create_booking(
    tenant_id: UUID | str,
    data: dict[str, Any],
) -> Booking:
    """
    PUB-BKG-002: Creates a new lodging booking reservation.
    Enforces room availability, 15-minute holding period, and 18% statutory tax math.
    Emits an unguessable 128-bit access token for secure public retrieval.
    """
    check_in_raw = data["check_in"]
    check_out_raw = data["check_out"]

    check_in = (
        check_in_raw
        if isinstance(check_in_raw, date)
        else datetime.strptime(str(check_in_raw), "%Y-%m-%d").date()
    )
    check_out = (
        check_out_raw
        if isinstance(check_out_raw, date)
        else datetime.strptime(str(check_out_raw), "%Y-%m-%d").date()
    )

    if check_out <= check_in:
        raise ValidationError(
            "checkOut date must be strictly after checkIn date (minimum 1 night)."
        )

    today = timezone.localdate()
    if check_in < today:
        raise ValidationError(f"checkIn date cannot be in the past (today is {today}).")

    room_slug = data.get("room_slug")
    room_type_id = data.get("room_type_id")

    RoomType = _get_room_type_model()
    room_type = None
    if room_slug:
        room_type = RoomType.objects.filter(
            tenant_id=tenant_id,
            slug=room_slug,
            is_published=True,
        ).first()
    elif room_type_id:
        room_type = RoomType.objects.filter(
            tenant_id=tenant_id,
            id=room_type_id,
            is_published=True,
        ).first()

    if not room_type:
        raise NotFoundError("The requested room type was not found or is unpublished.")

    # Verify inventory availability (Known Problem 3)
    if not check_room_availability(tenant_id, room_type.id, check_in, check_out):
        raise RoomUnavailableError(
            detail=f"Room '{room_type.name}' is sold out for the dates {check_in} to {check_out}."
        )

    nights = (check_out - check_in).days
    nightly_rate_minor = room_type.base_price_minor
    room_total_minor = nightly_rate_minor * nights

    add_ons = data.get("add_ons", [])
    add_ons_total_minor = sum(
        int(addon.get("priceMinor", addon.get("price_minor", 0))) for addon in add_ons
    )

    subtotal_minor = room_total_minor + add_ons_total_minor
    # 18% statutory Kenya tax (16% VAT + 2% Catering Levy)
    tax_minor = int(round(subtotal_minor * 0.18))
    total_minor = subtotal_minor + tax_minor

    access_token = secrets.token_urlsafe(32)
    booking_count = Booking.objects.filter(tenant_id=tenant_id).count() + 1
    current_year = timezone.now().year
    reference = f"SH-{current_year}-{booking_count:04d}"

    hold_expires_at = timezone.now() + timedelta(minutes=15)
    initial_status = data.get("status", "confirmed")

    guest_details = data.get("guest_details", {})
    first_name = guest_details.get("first_name", data.get("customer_first_name", ""))
    last_name = guest_details.get("last_name", data.get("customer_last_name", ""))
    email = guest_details.get("email", data.get("customer_email", ""))
    phone = guest_details.get("phone", data.get("customer_phone", ""))
    special_requests = guest_details.get("special_requests", data.get("special_requests", ""))

    guests_info = data.get("guests", {})
    adults = int(guests_info.get("adults", data.get("adults", 1)))
    children = int(guests_info.get("children", data.get("children", 0)))

    with transaction.atomic():
        booking = cast(
            Booking,
            Booking.objects.create(
                tenant_id=tenant_id,
                reference=reference,
                access_token=access_token,
                room_type=room_type,
                room_title=room_type.name,
                room_slug=room_type.slug,
                check_in=check_in,
                check_out=check_out,
                nights=nights,
                adults=adults,
                children=children,
                guest_first_name=first_name,
                guest_last_name=last_name,
                guest_email=email,
                guest_phone=phone,
                special_requests=special_requests,
                status=initial_status,
                hold_expires_at=hold_expires_at,
                nightly_rate_minor=nightly_rate_minor,
                room_total_minor=room_total_minor,
                add_ons_total_minor=add_ons_total_minor,
                subtotal_minor=subtotal_minor,
                tax_minor=tax_minor,
                total_minor=total_minor,
                currency=room_type.currency,
                add_ons=add_ons,
            ),
        )

        record_audit_event(
            tenant_id=str(tenant_id),
            action="booking.created",
            user_id=None,
            resource_type="Booking",
            resource_id=str(booking.id),
            changes={
                "reference": booking.reference,
                "room_slug": booking.room_slug,
                "status": booking.status,
                "total_minor": booking.total_minor,
            },
        )

        enqueue_outbox_message(
            tenant_id=str(tenant_id),
            event_type="booking.created",
            payload={
                "booking_id": str(booking.id),
                "reference": booking.reference,
                "customer_email": booking.guest_email,
                "check_in": str(booking.check_in),
                "check_out": str(booking.check_out),
                "total_minor": booking.total_minor,
            },
        )

        return booking


def check_in_booking(
    booking: Booking,
    room_id: UUID | str,
    actor_id: str | None = None,
) -> Booking:
    """
    ADM-BKG-004: Performs guest check-in arrival ceremony:
    - Assigns physical room unit from inventory.
    - Transitions room status to 'occupied'.
    - Transitions booking status to 'checked_in'.
    """
    if booking.status not in ["confirmed", "pending_payment"]:
        raise InvalidStateTransitionError(
            detail=f"Cannot check in booking with status '{booking.status}'."
        )

    Room = _get_room_model()
    room = Room.objects.filter(
        tenant_id=booking.tenant_id,
        id=room_id,
    ).first()
    if not room:
        raise NotFoundError(f"Physical room '{room_id}' not found.")

    if room.room_type_id != booking.room_type_id:
        raise ValidationError(
            f"Room '{room.room_number}' belongs to room type '{room.room_type_id}', "
            f"which does not match booking room type '{booking.room_type_id}'."
        )

    if room.status not in ["available", "cleaning"]:
        raise InvalidStateTransitionError(
            detail=f"Room '{room.room_number}' is currently '{room.status}' and cannot be assigned."
        )

    with transaction.atomic():
        room.status = "occupied"
        room.version += 1
        room.save(update_fields=["status", "version", "updated_at"])

        booking.assigned_room = room
        booking.status = "checked_in"
        booking.version += 1
        booking.save(update_fields=["assigned_room", "status", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(booking.tenant_id),
            action="booking.checked_in",
            user_id=actor_id,
            resource_type="Booking",
            resource_id=str(booking.id),
            changes={
                "room_id": str(room.id),
                "room_number": room.room_number,
                "new_status": "checked_in",
            },
        )

        enqueue_outbox_message(
            tenant_id=str(booking.tenant_id),
            event_type="booking.checked_in",
            payload={
                "booking_id": str(booking.id),
                "reference": booking.reference,
                "room_number": room.room_number,
            },
        )

        return booking
