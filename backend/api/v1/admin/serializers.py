"""Serializers for tenant administration (ADM) endpoints."""

from typing import Any

from rest_framework import serializers


class AdminRoomTypeSerializer(serializers.Serializer[Any]):
    """ADM-CAT-001: Staff room type specification."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    description = serializers.CharField()
    baseOccupancy = serializers.IntegerField(source="base_occupancy")
    maxOccupancy = serializers.IntegerField(source="max_occupancy")
    basePriceMinor = serializers.IntegerField(source="base_price_minor")
    currency = serializers.CharField()
    priceDisplay = serializers.SerializerMethodField()
    amenities = serializers.ListField(child=serializers.CharField(), default=list)
    images = serializers.ListField(child=serializers.CharField(), default=list)
    isPublished = serializers.BooleanField(source="is_published")
    version = serializers.IntegerField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    def get_priceDisplay(self, obj: Any) -> str:
        minor = getattr(obj, "base_price_minor", 0)
        curr = getattr(obj, "currency", "KES")
        major = minor / 100.0
        return f"{curr} {major:,.0f}/night"


class AdminRoomListItemSerializer(serializers.Serializer[Any]):
    """ADM-ROM-001: Staff room unit list item."""

    id = serializers.UUIDField()
    roomNumber = serializers.CharField(source="room_number")
    floor = serializers.CharField()
    status = serializers.CharField()
    notes = serializers.CharField()
    roomType = serializers.SerializerMethodField()
    version = serializers.IntegerField()
    updatedAt = serializers.DateTimeField(source="updated_at")

    def get_roomType(self, obj: Any) -> dict[str, Any]:
        rt = getattr(obj, "room_type", None)
        if not rt:
            return {}
        return {
            "id": str(rt.id),
            "name": rt.name,
            "slug": rt.slug,
            "basePriceMinor": rt.base_price_minor,
            "currency": rt.currency,
        }


class AdminRoomCreateSerializer(serializers.Serializer[Any]):
    """ADM-ROM-002: Add new room unit to property inventory."""

    roomTypeId = serializers.UUIDField(source="room_type_id")
    roomNumber = serializers.CharField(source="room_number", max_length=50)
    floor = serializers.CharField(required=False, allow_blank=True, default="", max_length=50)
    status = serializers.ChoiceField(
        choices=["available", "occupied", "cleaning", "maintenance", "out_of_order"],
        default="available",
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class AdminRoomStatusUpdateSerializer(serializers.Serializer[Any]):
    """ADM-ROM-003: Update room housekeeping / operational status."""

    status = serializers.ChoiceField(
        choices=["available", "occupied", "cleaning", "maintenance", "out_of_order"],
    )
    notes = serializers.CharField(required=False, allow_blank=True)


class AdminMenuItemSerializer(serializers.Serializer[Any]):
    """ADM-MNU-001: Staff view of menu item with cost and station."""

    id = serializers.UUIDField()
    categoryId = serializers.UUIDField(source="category_id")
    categoryName = serializers.SerializerMethodField()
    name = serializers.CharField()
    slug = serializers.CharField()
    description = serializers.CharField()
    priceMinor = serializers.IntegerField(source="price_minor")
    currency = serializers.CharField()
    station = serializers.CharField()
    dietaryTags = serializers.ListField(child=serializers.CharField(), source="dietary_tags")
    allergens = serializers.ListField(child=serializers.CharField())
    imageUrl = serializers.CharField(source="image_url", allow_blank=True)
    isAvailable = serializers.BooleanField(source="is_available")
    version = serializers.IntegerField()
    updatedAt = serializers.DateTimeField(source="updated_at")

    def get_categoryName(self, obj: Any) -> str:
        cat = getattr(obj, "category", None)
        return str(cat.name) if cat else ""


class AdminMenuItemCreateUpdateSerializer(serializers.Serializer[Any]):
    """ADM-MNU-002 & ADM-MNU-003: Create or update menu item details."""

    categoryId = serializers.UUIDField(source="category_id")
    name = serializers.CharField(max_length=255)
    slug = serializers.SlugField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    priceMinor = serializers.IntegerField(source="price_minor")
    currency = serializers.CharField(required=False, default="KES", max_length=3)
    station = serializers.ChoiceField(
        choices=["kitchen", "bar", "grill", "pastry"],
        default="kitchen",
    )
    dietaryTags = serializers.ListField(
        child=serializers.CharField(),
        source="dietary_tags",
        required=False,
        default=list,
    )
    allergens = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
    )
    imageUrl = serializers.CharField(
        source="image_url",
        required=False,
        allow_blank=True,
        default="",
    )
    isAvailable = serializers.BooleanField(source="is_available", required=False, default=True)


class AdminKitchenOrderItemSerializer(serializers.Serializer[Any]):
    """Line item displayed on kitchen display system / Kanban ticket."""

    id = serializers.UUIDField()
    itemName = serializers.CharField(source="item_name")
    quantity = serializers.IntegerField()
    station = serializers.CharField()
    specialNotes = serializers.CharField(source="special_notes")
    modifiers = serializers.ListField(child=serializers.CharField(), default=list)


class AdminKitchenOrderSerializer(serializers.Serializer[Any]):
    """ADM-KIT-001: Kitchen order ticket for Kanban board."""

    id = serializers.UUIDField()
    sequentialId = serializers.CharField(source="sequential_id")
    fulfillment = serializers.CharField()
    status = serializers.CharField()
    tableNumber = serializers.SerializerMethodField()
    roomNumber = serializers.CharField(source="room_number")
    customerName = serializers.CharField(source="customer_name")
    specialInstructions = serializers.CharField(source="special_instructions")
    items = AdminKitchenOrderItemSerializer(many=True)
    version = serializers.IntegerField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    def get_tableNumber(self, obj: Any) -> str:
        table = getattr(obj, "table", None)
        return str(table.table_number) if table else ""


class AdminKitchenOrderStatusUpdateSerializer(serializers.Serializer[Any]):
    """ADM-KIT-002: Transition order status across fulfillment pipeline."""

    status = serializers.ChoiceField(
        choices=[
            "received",
            "preparing",
            "ready",
            "ready_for_pickup",
            "on_the_way",
            "dispatched",
            "served",
            "collected",
            "delivered",
            "completed",
            "cancelled",
        ],
    )
