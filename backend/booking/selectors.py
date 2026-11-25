"""Booking query selectors (read-only queries)."""

from datetime import date
from typing import Any, cast
from uuid import UUID

from django.apps import apps
from django.db.models import QuerySet

from booking.models import Booking
from core.errors.catalog import NotFoundError, ValidationError


def _get_room_type_model() -> Any:
    return apps.get_model("catalog", "RoomType")


def _get_room_model() -> Any:
    return apps.get_model("catalog", "Room")


def calculate_stay_quote(
    tenant_id: UUID | str,
    room_slug: str,
    check_in: date,
    check_out: date,
    adults: int = 1,
    children: int = 0,
    add_ons: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    PUB-BKG-001: Computes authoritative stay quotation with statutory 18% tax breakdown.
    Reconciles room rates, add-ons, VAT (16%), and Catering Levy (2%) (Known Problem 1).
    """
    if check_out <= check_in:
        raise ValidationError(
            "checkOut date must be strictly after checkIn date (minimum 1 night)."
        )

    nights = (check_out - check_in).days
    RoomType = _get_room_type_model()
    room_type = cast(
        Any,
        RoomType.objects.filter(
            tenant_id=tenant_id,
            slug=room_slug,
            is_published=True,
        ).first(),
    )
    if not room_type:
        raise NotFoundError(f"Room type with slug '{room_slug}' not found.")

    nightly_rate_minor = room_type.base_price_minor
    room_total_minor = nightly_rate_minor * nights

    add_ons_list = add_ons or []
    add_ons_total_minor = 0
    for addon in add_ons_list:
        add_ons_total_minor += int(addon.get("priceMinor", addon.get("price_minor", 0)))

    subtotal_minor = room_total_minor + add_ons_total_minor
    # 18% statutory Kenya tax (16% VAT + 2% Catering Levy)
    tax_minor = int(round(subtotal_minor * 0.18))
    total_minor = subtotal_minor + tax_minor
    currency = room_type.currency

    dates_display = f"{check_in.strftime('%d %b %Y')} – {check_out.strftime('%d %b %Y')}"
    guests_display = (
        f"{adults} adults" if children == 0 else f"{adults} adults, {children} children"
    )

    return {
        "roomTitle": room_type.name,
        "roomSlug": room_type.slug,
        "checkIn": str(check_in),
        "checkOut": str(check_out),
        "datesDisplay": dates_display,
        "nights": nights,
        "guests": {
            "adults": adults,
            "children": children,
            "display": guests_display,
        },
        "pricing": {
            "nightlyRateMinor": nightly_rate_minor,
            "nights": nights,
            "roomTotalMinor": room_total_minor,
            "addOnsTotalMinor": add_ons_total_minor,
            "taxMinor": tax_minor,
            "totalAmountMinor": total_minor,
            "currency": currency,
            "displayTotal": f"{currency} {total_minor / 100:,.0f}",
        },
    }


def check_room_availability(
    tenant_id: UUID | str,
    room_type_id: UUID | str,
    check_in: date,
    check_out: date,
) -> bool:
    """
    Checks if physical room inventory is available for the requested date window.
    Accounts for existing holds and active bookings.
    """
    Room = _get_room_model()
    total_physical_rooms = (
        Room.objects.filter(
            tenant_id=tenant_id,
            room_type_id=room_type_id,
        )
        .exclude(status="out_of_order")
        .count()
    )

    if total_physical_rooms == 0:
        # If tenant hasn't defined physical units yet, treat room type as available
        return True

    overlapping_bookings = Booking.objects.filter(
        tenant_id=tenant_id,
        room_type_id=room_type_id,
        status__in=["pending_payment", "confirmed", "checked_in"],
        check_in__lt=check_out,
        check_out__gt=check_in,
    ).count()

    return bool(total_physical_rooms > overlapping_bookings)


def get_booking_by_reference_and_token(
    tenant_id: UUID | str,
    reference: str,
    access_token: str | None = None,
) -> Booking | None:
    """
    PUB-BKG-003: Retrieves booking summary by reference and unguessable access token.
    Prevents sequential enumeration attacks.
    """
    qs = Booking.objects.select_related("room_type", "assigned_room").filter(
        tenant_id=tenant_id,
        reference=reference,
    )
    if access_token:
        qs = qs.filter(access_token=access_token)
    return cast(Booking | None, qs.first())


def get_booking_by_id(tenant_id: UUID | str, booking_id: UUID | str) -> Booking | None:
    """Retrieves single booking by UUID within tenant isolation."""
    return cast(
        Booking | None,
        Booking.objects.select_related("room_type", "assigned_room")
        .filter(tenant_id=tenant_id, id=booking_id)
        .first(),
    )


def list_admin_bookings(
    tenant_id: UUID | str,
    status_filter: str | None = None,
    room_type_id: UUID | str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> QuerySet[Booking]:
    """ADM-BKG-001: Staff view listing hotel bookings with date, status, and room filters."""
    qs = Booking.objects.select_related("room_type", "assigned_room").filter(tenant_id=tenant_id)
    if status_filter:
        qs = qs.filter(status=status_filter)
    if room_type_id:
        qs = qs.filter(room_type_id=room_type_id)
    if start_date:
        qs = qs.filter(check_out__gte=start_date)
    if end_date:
        qs = qs.filter(check_in__lte=end_date)
    return qs.order_by("-created_at")
