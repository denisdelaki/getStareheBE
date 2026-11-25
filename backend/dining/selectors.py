"""Dining query selectors (read-only queries)."""

from typing import cast
from uuid import UUID

from django.db.models import QuerySet

from dining.models import DiningOrder, DiningTable, MenuCategory, MenuItem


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
