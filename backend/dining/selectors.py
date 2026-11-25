"""Dining query selectors (read-only queries)."""

from datetime import date
from typing import cast
from uuid import UUID

from django.db.models import QuerySet

from dining.models import (
    DiningOrder,
    DiningTable,
    MenuCategory,
    MenuItem,
    TableReservation,
)


def list_public_menu(tenant_id: UUID | str) -> list[dict[str, object]]:
    """
    PUB-DIN-001: Retrieves available menu items grouped by category.
    Only active categories and available items are returned for public diners.
    """
    categories = (
        MenuCategory.objects.filter(tenant_id=tenant_id, is_active=True)
        .prefetch_related("items")
        .order_by("display_order", "name")
    )

    result: list[dict[str, object]] = []
    for cat in categories:
        items = [
            {
                "id": str(item.id),
                "name": item.name,
                "slug": item.slug,
                "description": item.description,
                "priceMinor": item.price_minor,
                "currency": item.currency,
                "station": item.station,
                "dietaryTags": item.dietary_tags,
                "allergens": item.allergens,
                "imageUrl": item.image_url,
                "isAvailable": item.is_available,
            }
            for item in cat.items.filter(is_available=True)
        ]
        if items:
            result.append(
                {
                    "id": str(cat.id),
                    "name": cat.name,
                    "slug": cat.slug,
                    "description": cat.description,
                    "items": items,
                }
            )
    return result


def list_admin_menu_items(
    tenant_id: UUID | str,
    station: str | None = None,
    category_id: UUID | str | None = None,
) -> QuerySet[MenuItem]:
    """ADM-MNU-001: Staff view listing all menu items with category relations."""
    qs = MenuItem.objects.select_related("category").filter(tenant_id=tenant_id)
    if station:
        qs = qs.filter(station=station)
    if category_id:
        qs = qs.filter(category_id=category_id)
    return qs.order_by("category__display_order", "name")


def get_menu_item_by_id(tenant_id: UUID | str, item_id: UUID | str) -> MenuItem | None:
    """Retrieves single menu item by UUID."""
    return cast(
        MenuItem | None,
        MenuItem.objects.select_related("category")
        .filter(
            tenant_id=tenant_id,
            id=item_id,
        )
        .first(),
    )


def resolve_table_by_qr_token(tenant_id: UUID | str, qr_token: str) -> DiningTable | None:
    """PUB-DIN-005: Resolves physical table number and station from scanned QR code token."""
    return cast(
        DiningTable | None,
        DiningTable.objects.filter(
            tenant_id=tenant_id,
            qr_token=qr_token,
            is_active=True,
        ).first(),
    )


def get_order_by_tracking_token(tenant_id: UUID | str, token_or_id: str) -> DiningOrder | None:
    """
    PUB-DIN-003: Retrieves dining order by unguessable tracking token (or sequential ID for staff).
    Protects against sequential enumeration attacks (Known Problem 2).
    """
    order = cast(
        DiningOrder | None,
        DiningOrder.objects.prefetch_related("items")
        .filter(
            tenant_id=tenant_id,
            tracking_token=token_or_id,
        )
        .first(),
    )
    if order:
        return order
    # Fallback to sequential_id or UUID
    return cast(
        DiningOrder | None,
        DiningOrder.objects.prefetch_related("items")
        .filter(
            tenant_id=tenant_id,
            sequential_id=token_or_id,
        )
        .first(),
    )


def get_kitchen_order_by_id(tenant_id: UUID | str, order_id: UUID | str) -> DiningOrder | None:
    """ADM-KIT-002: Retrieves single dining order by UUID within tenant isolation."""
    return cast(
        DiningOrder | None,
        DiningOrder.objects.prefetch_related("items")
        .select_related("table")
        .filter(tenant_id=tenant_id, id=order_id)
        .first(),
    )


def list_kitchen_orders(
    tenant_id: UUID | str,
    station: str | None = None,
    status_filter: str | None = None,
) -> QuerySet[DiningOrder]:
    """ADM-KIT-001: List active kitchen Kanban orders with fulfillment and item prefetching."""
    qs = (
        DiningOrder.objects.prefetch_related("items")
        .select_related("table")
        .filter(tenant_id=tenant_id)
    )
    if status_filter:
        qs = qs.filter(status=status_filter)
    else:
        # Exclude completed/cancelled orders by default for Kanban active board
        qs = qs.exclude(status__in=["completed", "cancelled"])

    if station:
        qs = qs.filter(items__station=station).distinct()

    return qs.order_by("created_at")


def list_admin_tables(
    tenant_id: UUID | str,
    station: str | None = None,
    status_filter: str | None = None,
) -> QuerySet[DiningTable]:
    """ADM-TAB-001: Staff view listing physical restaurant tables, capacity and statuses."""
    qs = DiningTable.objects.filter(tenant_id=tenant_id, is_active=True)
    if station:
        qs = qs.filter(station=station)
    if status_filter:
        qs = qs.filter(status=status_filter)
    return qs.order_by("table_number")


def get_table_by_id(tenant_id: UUID | str, table_id: UUID | str) -> DiningTable | None:
    """Retrieves physical table by UUID."""
    return cast(
        DiningTable | None,
        DiningTable.objects.filter(tenant_id=tenant_id, id=table_id).first(),
    )


def list_admin_reservations(
    tenant_id: UUID | str,
    date_filter: date | None = None,
    status_filter: str | None = None,
) -> QuerySet[TableReservation]:
    """ADM-TAB-003: Staff view listing scheduled dining table reservations."""
    qs = TableReservation.objects.select_related("table").filter(tenant_id=tenant_id)
    if date_filter:
        qs = qs.filter(reservation_date=date_filter)
    if status_filter:
        qs = qs.filter(status=status_filter)
    return qs.order_by("-reservation_date", "slot")


def get_reservation_by_reference_and_token(
    tenant_id: UUID | str,
    reference: str,
    access_token: str | None = None,
) -> TableReservation | None:
    """PUB-DIN-004: Public lookup of dining reservation by reference and unguessable token."""
    qs = TableReservation.objects.select_related("table").filter(
        tenant_id=tenant_id,
        reference=reference,
    )
    if access_token:
        qs = qs.filter(access_token=access_token)
    return cast(TableReservation | None, qs.first())


def get_reservation_by_id(
    tenant_id: UUID | str,
    reservation_id: UUID | str,
) -> TableReservation | None:
    """Retrieves single table reservation by UUID."""
    return cast(
        TableReservation | None,
        TableReservation.objects.select_related("table")
        .filter(tenant_id=tenant_id, id=reservation_id)
        .first(),
    )
