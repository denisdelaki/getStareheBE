"""Dining mutation services (business logic and transactions)."""

from typing import Any, cast
from uuid import UUID

from django.db import transaction

from core.audit.services import record_audit_event
from dining.models import MenuCategory, MenuItem


def create_menu_category(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> MenuCategory:
    """Creates a new MenuCategory record within tenant scope."""
    with transaction.atomic():
        category = cast(
            MenuCategory,
            MenuCategory.objects.create(
                tenant_id=tenant_id,
                name=data["name"],
                slug=data["slug"],
                description=data.get("description", ""),
                display_order=data.get("display_order", 0),
                is_active=data.get("is_active", True),
            ),
        )
        record_audit_event(
            tenant_id=str(tenant_id),
            action="dining.category.created",
            user_id=actor_id,
            resource_type="MenuCategory",
            resource_id=str(category.id),
            changes={"slug": category.slug, "name": category.name},
        )
        return category


def create_menu_item(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> MenuItem:
    """ADM-MNU-002: Adds a new culinary dish to tenant menu catalog."""
    with transaction.atomic():
        item = cast(
            MenuItem,
            MenuItem.objects.create(
                tenant_id=tenant_id,
                category_id=data["category_id"],
                name=data["name"],
                slug=data["slug"],
                description=data.get("description", ""),
                price_minor=data["price_minor"],
                currency=data.get("currency", "KES"),
                station=data.get("station", "kitchen"),
                dietary_tags=data.get("dietary_tags", []),
                allergens=data.get("allergens", []),
                image_url=data.get("image_url", ""),
                is_available=data.get("is_available", True),
            ),
        )
        record_audit_event(
            tenant_id=str(tenant_id),
            action="dining.menu_item.created",
            user_id=actor_id,
            resource_type="MenuItem",
            resource_id=str(item.id),
            changes={"slug": item.slug, "name": item.name, "price_minor": item.price_minor},
        )
        return item


def update_menu_item(
    item: MenuItem,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> MenuItem:
    """ADM-MNU-003: Updates dish details, price, recipe, allergens, or station."""
    with transaction.atomic():
        fields = [
            "name",
            "description",
            "price_minor",
            "currency",
            "station",
            "dietary_tags",
            "allergens",
            "image_url",
            "is_available",
        ]
        if "category_id" in data:
            item.category_id = data["category_id"]

        for f in fields:
            if f in data:
                setattr(item, f, data[f])

        item.version += 1
        item.save()

        record_audit_event(
            tenant_id=str(item.tenant_id),
            action="dining.menu_item.updated",
            user_id=actor_id,
            resource_type="MenuItem",
            resource_id=str(item.id),
            changes={"version": item.version},
        )
        return item
