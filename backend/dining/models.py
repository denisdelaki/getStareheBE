"""Dining domain models: Menu Categories, Dishes, and Kitchen Station assignments."""

from django.db import models

from core.concurrency.optimistic import ConcurrentUpdateMixin
from core.tenancy.models import TenantOwnedModel


class MenuCategory(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Culinary menu group (e.g. Starters, Main Course, Cocktails, Desserts).
    - Tenant-isolated and protected by PostgreSQL RLS.
    """

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100)
    description = models.TextField(blank=True, default="")
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "dining_menu_categories"
        ordering = ["display_order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "slug"],
                name="unique_tenant_menu_category_slug",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.slug})"


class MenuItem(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Culinary menu dish item:
    - Base price stored in integer minor currency units.
    - Kitchen station assignment (kitchen, bar, grill, pastry).
    - Dietary and allergen tags (vegan, vegetarian, gluten_free, nut_free).
    - Optional modifier groups for customizable options.
    """

    STATION_CHOICES = (
        ("kitchen", "Main Kitchen"),
        ("bar", "Bar & Beverage"),
        ("grill", "Grill Station"),
        ("pastry", "Pastry & Bakery"),
    )

    category = models.ForeignKey(
        MenuCategory,
        on_delete=models.PROTECT,
        related_name="items",
        db_index=True,
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    description = models.TextField(blank=True, default="")
    price_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="KES")
    station = models.CharField(
        max_length=30,
        choices=STATION_CHOICES,
        default="kitchen",
        db_index=True,
    )
    dietary_tags = models.JSONField(default=list, blank=True)
    allergens = models.JSONField(default=list, blank=True)
    image_url = models.URLField(blank=True, default="")
    is_available = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "dining_menu_items"
        ordering = ["category__display_order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "slug"],
                name="unique_tenant_menu_item_slug",
            )
        ]
        indexes = [
            models.Index(fields=["tenant_id", "is_available", "station"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.price_minor} {self.currency})"
