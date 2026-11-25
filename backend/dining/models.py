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


class DiningTable(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Physical dining table in a property restaurant/bar:
    - qr_token: Secret token encoded inside printed table QR codes.
    - Resolves table number, station, and occupancy without client-side ID enumeration.
    """

    STATUS_CHOICES = (
        ("available", "Available"),
        ("occupied", "Occupied"),
        ("reserved", "Reserved"),
    )

    table_number = models.CharField(max_length=50)
    capacity = models.PositiveIntegerField(default=4)
    station = models.CharField(max_length=50, default="main_dining")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="available",
        db_index=True,
    )
    qr_token = models.CharField(max_length=64, unique=True, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "dining_tables"
        ordering = ["table_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "table_number"],
                name="unique_tenant_table_number",
            )
        ]

    def __str__(self) -> str:
        return f"Table {self.table_number} ({self.station}: {self.status})"


class TableReservation(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Dining table reservation (PUB-DIN-004, ADM-TAB-003, ADM-TAB-004):
    - reference: Unique reference code for booking (e.g. 'RES-2026-0001').
    - access_token: Unguessable token preventing reservation enumeration.
    - status: confirmed -> seated -> completed / cancelled / no_show.
    """

    STATUS_CHOICES = (
        ("confirmed", "Confirmed"),
        ("seated", "Seated"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
        ("no_show", "No Show"),
    )

    reference = models.CharField(max_length=50, db_index=True)
    access_token = models.CharField(max_length=64, db_index=True)
    table = models.ForeignKey(
        DiningTable,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reservations",
    )
    customer_name = models.CharField(max_length=255)
    customer_email = models.EmailField(db_index=True)
    customer_phone = models.CharField(max_length=50, blank=True, default="")
    reservation_date = models.DateField(db_index=True)
    slot = models.CharField(max_length=50, db_index=True)
    party_size = models.PositiveIntegerField(default=2)
    seating_area = models.CharField(max_length=50, default="main_dining")
    special_requests = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="confirmed",
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "dining_table_reservations"
        ordering = ["-reservation_date", "slot"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "reference"],
                name="unique_tenant_table_reservation_ref",
            )
        ]
        indexes = [
            models.Index(fields=["tenant_id", "reservation_date", "slot"]),
            models.Index(fields=["tenant_id", "status"]),
        ]

    def __str__(self) -> str:
        return f"Reservation {self.reference} [{self.customer_name}: {self.party_size} pax]"


class DiningOrder(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Guest and room service dining order:
    - tracking_token: Unguessable 128-bit URL-safe token preventing order enumeration (Item 2).
    - sequential_id: Human-readable receipt number (e.g. 'SH-1048') for kitchen/customer display.
    - fulfillment: dine_in, takeaway, delivery, room_service.
    - status lifecycle: received -> preparing -> ready -> served -> completed (dine_in);
                        received -> preparing -> ready_for_pickup -> collected (takeaway);
                        received -> preparing -> dispatched -> delivered (delivery);
                        received -> preparing -> on_the_way -> delivered (room_service);
                        all support terminal transition: cancelled (Item 4).
    """

    FULFILLMENT_CHOICES = (
        ("dine_in", "Dine In"),
        ("takeaway", "Takeaway"),
        ("delivery", "Delivery"),
        ("room_service", "Room Service"),
    )

    STATUS_CHOICES = (
        ("received", "Received"),
        ("preparing", "Preparing"),
        ("ready", "Ready"),
        ("ready_for_pickup", "Ready for Pickup"),
        ("on_the_way", "On the Way"),
        ("dispatched", "Dispatched"),
        ("served", "Served"),
        ("collected", "Collected"),
        ("delivered", "Delivered"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    )

    sequential_id = models.CharField(max_length=50, db_index=True)
    tracking_token = models.CharField(max_length=64, unique=True, db_index=True)
    fulfillment = models.CharField(
        max_length=30,
        choices=FULFILLMENT_CHOICES,
        default="dine_in",
        db_index=True,
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="received",
        db_index=True,
    )
    table = models.ForeignKey(
        DiningTable,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="orders",
    )
    room_number = models.CharField(max_length=50, blank=True, default="")
    customer_name = models.CharField(max_length=255, blank=True, default="")
    customer_phone = models.CharField(max_length=50, blank=True, default="")
    special_instructions = models.TextField(blank=True, default="")
    subtotal_minor = models.BigIntegerField(default=0)
    tax_minor = models.BigIntegerField(default=0)
    total_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="KES")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "dining_orders"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "status", "-created_at"]),
            models.Index(fields=["tenant_id", "fulfillment", "status"]),
        ]

    def __str__(self) -> str:
        return f"Order {self.sequential_id} [{self.fulfillment}: {self.status}]"


class DiningOrderItem(TenantOwnedModel):
    """Line item within a DiningOrder."""

    order = models.ForeignKey(
        DiningOrder,
        on_delete=models.CASCADE,
        related_name="items",
    )
    menu_item = models.ForeignKey(
        MenuItem,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="order_lines",
    )
    item_name = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price_minor = models.BigIntegerField()
    total_price_minor = models.BigIntegerField()
    station = models.CharField(max_length=30, default="kitchen")
    special_notes = models.CharField(max_length=255, blank=True, default="")
    modifiers = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "dining_order_items"

    def __str__(self) -> str:
        return f"{self.quantity}x {self.item_name} ({self.total_price_minor})"
