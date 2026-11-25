"""Serializers for public tenant configuration and runtime theme tokens."""

from typing import Any

from rest_framework import serializers


class PublicTenantBrandingSerializer(serializers.Serializer[Any]):
    logoUrl = serializers.CharField(allow_blank=True, default="")
    faviconUrl = serializers.CharField(allow_blank=True, default="")
    heroTitle = serializers.CharField(default="")
    heroSubtitle = serializers.CharField(default="")
    primaryColor = serializers.CharField(default="#1b4d3e")
    accentColor = serializers.CharField(default="#c5a059")


class PublicTenantContactSerializer(serializers.Serializer[Any]):
    email = serializers.EmailField()
    phone = serializers.CharField(allow_blank=True, default="")
    address = serializers.CharField(allow_blank=True, default="")


class PublicTenantConfigSerializer(serializers.Serializer[Any]):
    """PUB-TEN-001 public tenant configuration payload."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    businessType = serializers.CharField()
    status = serializers.CharField()
    subdomain = serializers.CharField()
    capabilities = serializers.ListField(child=serializers.CharField())
    fulfillment = serializers.DictField(child=serializers.BooleanField())
    branding = PublicTenantBrandingSerializer()
    contact = PublicTenantContactSerializer()


class PublicTenantThemeSerializer(serializers.Serializer[Any]):
    """PUB-TEN-002 public runtime CSS variables and typography tokens."""

    primaryColor = serializers.CharField()
    accentColor = serializers.CharField()
    backgroundColor = serializers.CharField()
    surfaceColor = serializers.CharField()
    textColor = serializers.CharField()
    fontFamily = serializers.CharField()
    headingFontFamily = serializers.CharField()
    cssVariables = serializers.DictField(child=serializers.CharField())


class PublicRoomListItemSerializer(serializers.Serializer[Any]):
    """PUB-CAT-001: Room Type item in public catalog directory."""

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

    def get_priceDisplay(self, obj: Any) -> str:
        minor = getattr(obj, "base_price_minor", 0)
        curr = getattr(obj, "currency", "KES")
        major = minor / 100.0
        return f"{curr} {major:,.0f}/night"


class PublicRoomDetailSerializer(PublicRoomListItemSerializer):
    """PUB-CAT-003: Full room type detail, amenities, and policies."""

    version = serializers.IntegerField()


class PublicMenuItemSerializer(serializers.Serializer[Any]):
    """PUB-DIN-001: Individual dish inside public culinary menu category."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    description = serializers.CharField()
    priceMinor = serializers.IntegerField()
    currency = serializers.CharField()
    station = serializers.CharField()
    dietaryTags = serializers.ListField(child=serializers.CharField(), default=list)
    allergens = serializers.ListField(child=serializers.CharField(), default=list)
    imageUrl = serializers.CharField(allow_blank=True, default="")
    isAvailable = serializers.BooleanField()


class PublicMenuCategorySerializer(serializers.Serializer[Any]):
    """PUB-DIN-001: Menu category grouping dishes for public diner view."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    description = serializers.CharField()
    items = PublicMenuItemSerializer(many=True)


class PublicTableResolveSerializer(serializers.Serializer[Any]):
    """PUB-DIN-005: Scanned QR code physical table resolution."""

    id = serializers.UUIDField()
    tableNumber = serializers.CharField(source="table_number")
    capacity = serializers.IntegerField()
    station = serializers.CharField()


class PublicOrderItemInputSerializer(serializers.Serializer[Any]):
    """Line item input payload when placing a guest dining order."""

    menuItemId = serializers.UUIDField(source="menu_item_id")
    quantity = serializers.IntegerField(default=1, min_value=1)
    specialNotes = serializers.CharField(
        source="special_notes",
        required=False,
        allow_blank=True,
        default="",
        max_length=255,
    )
    modifiers = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
    )


class PublicOrderCreateSerializer(serializers.Serializer[Any]):
    """PUB-DIN-002: Guest dining order placement payload."""

    fulfillment = serializers.ChoiceField(
        choices=["dine_in", "takeaway", "delivery", "room_service"],
        default="dine_in",
    )
    tableId = serializers.UUIDField(
        source="table_id",
        required=False,
        allow_null=True,
        default=None,
    )
    roomNumber = serializers.CharField(
        source="room_number",
        required=False,
        allow_blank=True,
        default="",
        max_length=50,
    )
    customerName = serializers.CharField(
        source="customer_name",
        required=False,
        allow_blank=True,
        default="",
        max_length=255,
    )
    customerPhone = serializers.CharField(
        source="customer_phone",
        required=False,
        allow_blank=True,
        default="",
        max_length=50,
    )
    specialInstructions = serializers.CharField(
        source="special_instructions",
        required=False,
        allow_blank=True,
        default="",
    )
    items = PublicOrderItemInputSerializer(many=True)


class PublicOrderItemDetailSerializer(serializers.Serializer[Any]):
    """Line item representation in confirmed dining order."""

    id = serializers.UUIDField()
    itemName = serializers.CharField(source="item_name")
    quantity = serializers.IntegerField()
    unitPriceMinor = serializers.IntegerField(source="unit_price_minor")
    totalPriceMinor = serializers.IntegerField(source="total_price_minor")
    station = serializers.CharField()
    specialNotes = serializers.CharField(source="special_notes")
    modifiers = serializers.ListField(child=serializers.CharField(), default=list)


class PublicOrderDetailSerializer(serializers.Serializer[Any]):
    """PUB-DIN-003: Public dining order status and line items payload."""

    id = serializers.UUIDField()
    sequentialId = serializers.CharField(source="sequential_id")
    trackingToken = serializers.CharField(source="tracking_token")
    fulfillment = serializers.CharField()
    status = serializers.CharField()
    subtotalMinor = serializers.IntegerField(source="subtotal_minor")
    taxMinor = serializers.IntegerField(source="tax_minor")
    totalMinor = serializers.IntegerField(source="total_minor")
    currency = serializers.CharField()
    roomNumber = serializers.CharField(source="room_number")
    customerName = serializers.CharField(source="customer_name")
    specialInstructions = serializers.CharField(source="special_instructions")
    items = PublicOrderItemDetailSerializer(many=True)
    version = serializers.IntegerField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")
