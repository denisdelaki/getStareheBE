"""Dining query selectors (read-only queries)."""

from uuid import UUID

from django.db.models import QuerySet

from dining.models import MenuCategory, MenuItem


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
    return (
        MenuItem.objects.select_related("category")
        .filter(
            tenant_id=tenant_id,
            id=item_id,
        )
        .first()
    )
