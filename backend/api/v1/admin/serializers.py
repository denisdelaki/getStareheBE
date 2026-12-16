"""Serializers for tenant administration (ADM) endpoints."""

import base64
import binascii
import re
from typing import Any

from rest_framework import serializers

from api.v1.public.serializers import (
    ROOM_STATUS_DISPLAY,
    format_room_type_image_urls,
    format_room_unit_image_urls,
    summarize_room_type_status,
)

MAX_ROOM_IMAGE_COUNT = 5
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_BASE64_CHAR_LEN = 4 * ((MAX_IMAGE_BYTES + 2) // 3) + 64
SAFE_EXISTING_IMAGE_URL_RE = re.compile(r"^(https?://|/api/v1/public/rooms/|/assets/|/media/)")


def validate_catalog_images_input(images: list[str]) -> list[str]:
    """Validates uploaded data-URI images (JPEG, PNG, WebP <= 10 MB) or retained safe URLs."""
    for image in images:
        if image.startswith("data:"):
            header, separator, encoded = image.partition(",")
            if not separator or header not in (
                "data:image/jpeg;base64",
                "data:image/png;base64",
                "data:image/webp;base64",
            ):
                raise serializers.ValidationError(
                    "Images must be base64-encoded JPEG, PNG, or WebP files."
                )
            try:
                decoded = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError):
                raise serializers.ValidationError("Invalid base64 image data.") from None
            if len(decoded) == 0 or len(decoded) > MAX_IMAGE_BYTES:
                raise serializers.ValidationError("Each image must be non-empty and at most 10 MB.")
            if header == "data:image/jpeg;base64" and not decoded.startswith(b"\xff\xd8\xff"):
                raise serializers.ValidationError("Image content does not match JPEG format.")
            if header == "data:image/png;base64" and not decoded.startswith(b"\x89PNG\r\n\x1a\n"):
                raise serializers.ValidationError("Image content does not match PNG format.")
            if header == "data:image/webp;base64" and (
                not decoded.startswith(b"RIFF") or decoded[8:12] != b"WEBP"
            ):
                raise serializers.ValidationError("Image content does not match WebP format.")
        elif SAFE_EXISTING_IMAGE_URL_RE.match(image):
            continue
        else:
            raise serializers.ValidationError(
                "Images must be uploaded JPEG/PNG/WebP files or valid property image URLs."
            )
    return images


def resolve_saved_catalog_images(
    incoming_images: list[str],
    existing_raw_images: list[Any] | None,
    photo_prefix: str,
) -> list[str]:
    """
    Maps retained `/api/v1/public/rooms/.../images/<idx>` URLs back to their stored raw values
    so removing or reordering images during an edit never corrupts indices.
    """
    existing = list(existing_raw_images or [])
    idx_pattern = re.compile(re.escape(photo_prefix) + r"(\d+)(?:[?#]|$)")
    resolved: list[str] = []
    for item in incoming_images:
        match = idx_pattern.search(item)
        if match:
            old_idx = int(match.group(1))
            if 0 <= old_idx < len(existing) and isinstance(existing[old_idx], str):
                resolved.append(existing[old_idx])
            continue
        resolved.append(item)
    return resolved


class AdminRoomTypeSerializer(serializers.Serializer[Any]):
    """ADM-CAT-001: Staff room type specification, including images and live status summary."""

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
    images = serializers.SerializerMethodField()
    isPublished = serializers.BooleanField(source="is_published")
    status = serializers.SerializerMethodField()
    statusDisplay = serializers.SerializerMethodField()
    availableUnits = serializers.SerializerMethodField()
    occupiedUnits = serializers.SerializerMethodField()
    totalUnits = serializers.SerializerMethodField()
    version = serializers.IntegerField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    def _summary(self, obj: Any) -> dict[str, Any]:
        cache_attr = "_cached_admin_status_summary"
        cached = getattr(obj, cache_attr, None)
        if cached is None:
            cached = summarize_room_type_status(obj)
            setattr(obj, cache_attr, cached)
        return cached  # type: ignore[no-any-return]

    def get_priceDisplay(self, obj: Any) -> str:
        minor = getattr(obj, "base_price_minor", 0)
        curr = getattr(obj, "currency", "KES")
        major = minor / 100.0
        return f"{curr} {major:,.0f}/night"

    def get_images(self, obj: Any) -> list[str]:
        return format_room_type_image_urls(obj, include_unit_images=False)

    def get_status(self, obj: Any) -> str:
        return str(self._summary(obj)["status"])

    def get_statusDisplay(self, obj: Any) -> str:
        return str(self._summary(obj)["statusDisplay"])

    def get_availableUnits(self, obj: Any) -> int:
        return int(self._summary(obj)["availableUnits"])

    def get_occupiedUnits(self, obj: Any) -> int:
        return int(self._summary(obj)["occupiedUnits"])

    def get_totalUnits(self, obj: Any) -> int:
        return int(self._summary(obj)["totalUnits"])


class AdminRoomTypePageSerializer(serializers.Serializer[Any]):
    items = AdminRoomTypeSerializer(many=True)
    nextCursor = serializers.CharField(allow_null=True)
    hasMore = serializers.BooleanField()
    canCreate = serializers.BooleanField()


class AdminRoomTypeCreateSerializer(serializers.Serializer[Any]):
    name = serializers.CharField(max_length=255)
    description = serializers.CharField()
    basePriceMinor = serializers.IntegerField(
        source="base_price_minor", min_value=100, max_value=9_007_199_254_740_991
    )
    baseOccupancy = serializers.IntegerField(
        source="base_occupancy", required=False, min_value=1, max_value=20, default=2
    )
    maxOccupancy = serializers.IntegerField(
        source="max_occupancy", required=False, min_value=1, max_value=20, default=2
    )
    amenities = serializers.ListField(
        child=serializers.CharField(max_length=100), required=False, default=list
    )
    images = serializers.ListField(
        child=serializers.CharField(max_length=MAX_BASE64_CHAR_LEN),
        required=False,
        default=list,
        max_length=MAX_ROOM_IMAGE_COUNT,
    )
    isPublished = serializers.BooleanField(source="is_published", default=False)

    def validate_basePriceMinor(self, value: int) -> int:
        if value % 100:
            raise serializers.ValidationError("Enter the nightly rate in whole KES.")
        return value

    def validate_images(self, images: list[str]) -> list[str]:
        return validate_catalog_images_input(images)


class AdminRoomTypeUpdateSerializer(serializers.Serializer[Any]):
    name = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False, allow_blank=True)
    basePriceMinor = serializers.IntegerField(
        source="base_price_minor",
        required=False,
        min_value=100,
        max_value=9_007_199_254_740_991,
    )
    baseOccupancy = serializers.IntegerField(
        source="base_occupancy", required=False, min_value=1, max_value=20
    )
    maxOccupancy = serializers.IntegerField(
        source="max_occupancy", required=False, min_value=1, max_value=20
    )
    amenities = serializers.ListField(
        child=serializers.CharField(max_length=100), required=False
    )
    images = serializers.ListField(
        child=serializers.CharField(max_length=MAX_BASE64_CHAR_LEN),
        required=False,
        max_length=MAX_ROOM_IMAGE_COUNT,
    )
    isPublished = serializers.BooleanField(source="is_published", required=False)

    def validate_basePriceMinor(self, value: int) -> int:
        if value % 100:
            raise serializers.ValidationError("Enter the nightly rate in whole KES.")
        return value

    def validate_images(self, images: list[str]) -> list[str]:
        return validate_catalog_images_input(images)


class AdminRoomListItemSerializer(serializers.Serializer[Any]):
    """ADM-ROM-001: Staff room unit list item with current status and images."""

    id = serializers.UUIDField()
    roomNumber = serializers.CharField(source="room_number")
    floor = serializers.CharField()
    status = serializers.CharField()
    statusDisplay = serializers.SerializerMethodField()
    notes = serializers.CharField()
    images = serializers.SerializerMethodField()
    roomType = serializers.SerializerMethodField()
    version = serializers.IntegerField()
    updatedAt = serializers.DateTimeField(source="updated_at")

    def get_statusDisplay(self, obj: Any) -> str:
        st = str(getattr(obj, "status", "available"))
        return ROOM_STATUS_DISPLAY.get(st, st.replace("_", " ").title())

    def get_images(self, obj: Any) -> list[str]:
        return format_room_unit_image_urls(obj)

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
            "images": format_room_type_image_urls(rt, include_unit_images=False),
        }


class AdminRoomCreateSerializer(serializers.Serializer[Any]):
    """ADM-ROM-002: Add new room unit (with optional images) to property inventory."""

    roomTypeId = serializers.UUIDField(source="room_type_id")
    roomNumber = serializers.CharField(source="room_number", max_length=50)
    floor = serializers.CharField(required=False, allow_blank=True, default="", max_length=50)
    status = serializers.ChoiceField(
        choices=["available", "occupied", "cleaning", "maintenance", "out_of_order"],
        default="available",
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    images = serializers.ListField(
        child=serializers.CharField(max_length=MAX_BASE64_CHAR_LEN),
        required=False,
        default=list,
        max_length=MAX_ROOM_IMAGE_COUNT,
    )

    def validate_images(self, images: list[str]) -> list[str]:
        return validate_catalog_images_input(images)


class AdminRoomUpdateSerializer(serializers.Serializer[Any]):
    """Update physical room unit details, status, and images (add or remove)."""

    roomTypeId = serializers.UUIDField(source="room_type_id", required=False)
    roomNumber = serializers.CharField(source="room_number", max_length=50, required=False)
    floor = serializers.CharField(required=False, allow_blank=True, max_length=50)
    status = serializers.ChoiceField(
        choices=["available", "occupied", "cleaning", "maintenance", "out_of_order"],
        required=False,
    )
    notes = serializers.CharField(required=False, allow_blank=True)
    images = serializers.ListField(
        child=serializers.CharField(max_length=MAX_BASE64_CHAR_LEN),
        required=False,
        max_length=MAX_ROOM_IMAGE_COUNT,
    )

    def validate_images(self, images: list[str]) -> list[str]:
        return validate_catalog_images_input(images)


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

    categoryId = serializers.UUIDField(source="category_id", required=False)
    category = serializers.CharField(max_length=100, required=False, write_only=True)
    name = serializers.CharField(max_length=255)
    slug = serializers.SlugField(max_length=255, required=False, allow_blank=True)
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

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if not attrs.get("category_id") and not attrs.get("category"):
            raise serializers.ValidationError({"categoryId": "This field is required."})
        return attrs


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


class AdminBookingListItemSerializer(serializers.Serializer[Any]):
    """ADM-BKG-001: Staff view of hotel stay reservations."""

    id = serializers.UUIDField()
    reference = serializers.CharField()
    status = serializers.CharField()
    roomTypeId = serializers.UUIDField(source="room_type_id")
    memberLinked = serializers.SerializerMethodField()
    roomTitle = serializers.CharField(source="room_title")
    roomNumber = serializers.SerializerMethodField()
    guestName = serializers.SerializerMethodField()
    guestEmail = serializers.CharField(source="guest_email")
    guestPhone = serializers.CharField(source="guest_phone")
    checkIn = serializers.DateField(source="check_in")
    checkOut = serializers.DateField(source="check_out")
    nights = serializers.IntegerField()
    adults = serializers.IntegerField()
    children = serializers.IntegerField()
    totalMinor = serializers.IntegerField(source="total_minor")
    currency = serializers.CharField()
    createdAt = serializers.DateTimeField(source="created_at")
    version = serializers.IntegerField()

    def get_roomNumber(self, obj: Any) -> str:
        assigned = getattr(obj, "assigned_room", None)
        return str(assigned.room_number) if assigned and assigned.tenant_id == obj.tenant_id else ""

    def get_memberLinked(self, obj: Any) -> bool:
        return obj.member_id is not None

    def get_guestName(self, obj: Any) -> str:
        first = getattr(obj, "guest_first_name", "")
        last = getattr(obj, "guest_last_name", "")
        return f"{first} {last}".strip()


class AdminStayChangeSerializer(AdminBookingListItemSerializer):
    roomId = serializers.UUIDField(source="assigned_room_id")
    roomStatus = serializers.CharField(source="assigned_room.status")
    roomVersion = serializers.IntegerField(source="assigned_room.version")


class AdminStayCodeSerializer(AdminStayChangeSerializer):
    linkCode = serializers.SerializerMethodField()
    linkCodeExpiresAt = serializers.DateTimeField(source="link_code_expires_at")

    def get_linkCode(self, obj: Any) -> str:
        return str(self.context["link_code"])


class AdminBookingCheckInSerializer(serializers.Serializer[Any]):
    """ADM-BKG-004: Check-in arrival ceremony payload assigning physical room."""

    roomId = serializers.UUIDField(source="room_id")


class AdminTimelineBarSerializer(serializers.Serializer[Any]):
    """Timeline bar representing a confirmed or in-house stay."""

    bookingId = serializers.CharField()
    guestName = serializers.CharField()
    startDate = serializers.CharField()
    endDate = serializers.CharField()
    color = serializers.ChoiceField(choices=["gold", "dark"])
    status = serializers.ChoiceField(choices=["confirmed", "in_house"])


class AdminTimelineRowSerializer(serializers.Serializer[Any]):
    """ADM-BKG-002: Timeline matrix row for a physical room."""

    roomLabel = serializers.CharField()
    roomNumber = serializers.CharField()
    bars = AdminTimelineBarSerializer(many=True)


class SignedUploadRequestSerializer(serializers.Serializer[Any]):
    """ADM-UPL-001 & PUB-UPL-001: Request pre-signed direct S3 upload URL."""

    fileName = serializers.CharField(max_length=255)
    contentType = serializers.CharField(max_length=100)
    folder = serializers.CharField(required=False, default="uploads", max_length=50)


class SignedUploadResponseSerializer(serializers.Serializer[Any]):
    """Pre-signed direct S3 upload URL response."""

    uploadUrl = serializers.CharField()
    objectKey = serializers.CharField()
    bucket = serializers.CharField()
    expiresIn = serializers.IntegerField()


class AdminTableListItemSerializer(serializers.Serializer[Any]):
    """ADM-TAB-001: Staff view of restaurant table inventory."""

    id = serializers.UUIDField()
    tableNumber = serializers.CharField(source="table_number")
    capacity = serializers.IntegerField()
    station = serializers.CharField()
    status = serializers.CharField()
    qrToken = serializers.CharField(source="qr_token")
    isActive = serializers.BooleanField(source="is_active")
    version = serializers.IntegerField()


class AdminTableStatusUpdateSerializer(serializers.Serializer[Any]):
    """ADM-TAB-002: Update table occupancy status."""

    status = serializers.ChoiceField(choices=["available", "occupied", "reserved"])


class AdminTableReservationListItemSerializer(serializers.Serializer[Any]):
    """ADM-TAB-003: Staff view of scheduled dining table reservations."""

    id = serializers.UUIDField()
    reference = serializers.CharField()
    status = serializers.CharField()
    tableNumber = serializers.SerializerMethodField()
    customerName = serializers.CharField(source="customer_name")
    customerEmail = serializers.CharField(source="customer_email")
    customerPhone = serializers.CharField(source="customer_phone")
    reservationDate = serializers.DateField(source="reservation_date")
    slot = serializers.CharField()
    partySize = serializers.IntegerField(source="party_size")
    seatingArea = serializers.CharField(source="seating_area")
    specialRequests = serializers.CharField(source="special_requests")
    createdAt = serializers.DateTimeField(source="created_at")
    version = serializers.IntegerField()

    def get_tableNumber(self, obj: Any) -> str:
        table = getattr(obj, "table", None)
        return str(table.table_number) if table else ""


class AdminTableReservationCreateSerializer(serializers.Serializer[Any]):
    """ADM-TAB-004: Create scheduled table reservation by staff."""

    customerName = serializers.CharField(source="customer_name", max_length=255)
    customerEmail = serializers.EmailField(source="customer_email")
    customerPhone = serializers.CharField(
        source="customer_phone",
        required=False,
        allow_blank=True,
        default="",
        max_length=50,
    )
    reservationDate = serializers.DateField(source="reservation_date")
    slot = serializers.CharField(max_length=50)
    partySize = serializers.IntegerField(source="party_size", default=2, min_value=1)
    seatingArea = serializers.CharField(
        source="seating_area",
        required=False,
        default="main_dining",
        max_length=50,
    )
    specialRequests = serializers.CharField(
        source="special_requests",
        required=False,
        allow_blank=True,
        default="",
    )
    tableId = serializers.UUIDField(
        source="table_id",
        required=False,
        allow_null=True,
        default=None,
    )


class AdminServiceListItemSerializer(serializers.Serializer[Any]):
    """ADM-SRV-001: Staff view of catalog service/experience item."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    category = serializers.CharField()
    tag = serializers.CharField()
    headline = serializers.CharField()
    description = serializers.CharField()
    fullDescription = serializers.CharField(source="full_description")
    duration = serializers.CharField()
    priceKes = serializers.SerializerMethodField()
    price = serializers.SerializerMethodField()
    basePriceMinor = serializers.IntegerField(source="base_price_minor")
    currency = serializers.CharField()
    priceDisplay = serializers.SerializerMethodField()
    imageUrl = serializers.CharField(source="image_url")
    imageAlt = serializers.CharField(source="image_alt")
    inclusions = serializers.ListField(child=serializers.CharField())
    schedule = serializers.CharField()
    location = serializers.CharField()
    status = serializers.CharField()
    isPublished = serializers.BooleanField(source="is_published")
    visibility = serializers.SerializerMethodField()
    sortOrder = serializers.IntegerField(source="sort_order")
    version = serializers.IntegerField()

    def get_priceKes(self, obj: Any) -> int:
        return int(obj.base_price_minor // 100) if obj.base_price_minor else 0

    def get_price(self, obj: Any) -> int:
        return int(obj.base_price_minor // 100) if obj.base_price_minor else 0

    def get_priceDisplay(self, obj: Any) -> str:
        if obj.price_display:
            return str(obj.price_display)
        kes = int(obj.base_price_minor // 100) if obj.base_price_minor else 0
        return f"KES {kes:,}"

    def get_visibility(self, obj: Any) -> str:
        return "Active" if obj.is_published else "Draft"


class AdminServiceCreateSerializer(serializers.Serializer[Any]):
    """ADM-SRV-002: Create service / spa / transfer offering."""

    name = serializers.CharField(max_length=255)
    slug = serializers.SlugField(max_length=255)
    category = serializers.CharField(max_length=100, default="Experiences")
    tag = serializers.CharField(required=False, allow_blank=True, default="", max_length=50)
    headline = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    fullDescription = serializers.CharField(
        source="full_description", required=False, allow_blank=True, default=""
    )
    duration = serializers.CharField(required=False, allow_blank=True, default="", max_length=100)
    priceKes = serializers.IntegerField(required=False, default=0)
    basePriceMinor = serializers.IntegerField(source="base_price_minor", required=False, default=0)
    currency = serializers.CharField(required=False, default="KES", max_length=3)
    priceDisplay = serializers.CharField(
        source="price_display", required=False, allow_blank=True, default="", max_length=100
    )
    imageUrl = serializers.CharField(
        source="image_url", required=False, allow_blank=True, default="", max_length=500
    )
    imageAlt = serializers.CharField(
        source="image_alt", required=False, allow_blank=True, default="", max_length=255
    )
    images = serializers.ListField(
        child=serializers.CharField(max_length=4 * ((10 * 1024 * 1024 + 2) // 3) + 32),
        required=False,
        default=list,
        max_length=5,
    )
    inclusions = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    schedule = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    location = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)
    status = serializers.ChoiceField(
        choices=["draft", "published", "archived"], required=False, default="draft"
    )
    isPublished = serializers.BooleanField(source="is_published", required=False, default=False)
    sortOrder = serializers.IntegerField(source="sort_order", required=False, default=0)

    def validate_images(self, images: list[str]) -> list[str]:
        for image in images:
            header, separator, encoded = image.partition(",")
            if not separator or header not in ("data:image/jpeg;base64", "data:image/png;base64"):
                raise serializers.ValidationError(
                    "Images must be base64-encoded JPEG or PNG files."
                )
            try:
                decoded = base64.b64decode(encoded, validate=True)
            except (binascii.Error, ValueError):
                raise serializers.ValidationError("Invalid base64 image data.") from None
            if len(decoded) > 10 * 1024 * 1024:
                raise serializers.ValidationError("Each image must be at most 10 MB.")
            signature = (
                b"\xff\xd8\xff" if header == "data:image/jpeg;base64" else b"\x89PNG\r\n\x1a\n"
            )
            if not decoded.startswith(signature):
                raise serializers.ValidationError("Image content does not match its format.")
        return images


class AdminServicePublishSerializer(serializers.Serializer[Any]):
    """ADM-SRV-003: Toggle or update service published status."""

    publish = serializers.BooleanField(required=False, default=True)


class AdminStaffListItemSerializer(serializers.Serializer[Any]):
    """ADM-STF-001: Tenant employee directory item."""

    id = serializers.UUIDField()
    email = serializers.EmailField()
    firstName = serializers.CharField(source="first_name")
    lastName = serializers.CharField(source="last_name")
    name = serializers.SerializerMethodField()
    phone = serializers.CharField(allow_null=True, required=False)
    role = serializers.CharField()
    isActive = serializers.BooleanField(source="is_active")
    mustChangePassword = serializers.BooleanField(source="must_change_password")
    tempPasswordExpiresAt = serializers.DateTimeField(
        source="temp_password_expires_at", allow_null=True
    )
    createdAt = serializers.DateTimeField(source="created_at")

    def get_name(self, obj: Any) -> str:
        full = f"{getattr(obj, 'first_name', '')} {getattr(obj, 'last_name', '')}".strip()
        return full or str(getattr(obj, "email", ""))


class AdminStaffCreateRequestSerializer(serializers.Serializer[Any]):
    """ADM-STF-002: Tenant admin creates an employee account with autogenerated credentials."""

    email = serializers.EmailField(max_length=255)
    firstName = serializers.CharField(max_length=150, required=False, allow_blank=True)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    lastName = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    role = serializers.CharField(max_length=50, required=False, default="staff")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        first = (attrs.get("firstName") or attrs.get("first_name") or "").strip()
        last = (attrs.get("lastName") or attrs.get("last_name") or "").strip()
        full = (attrs.get("name") or "").strip()
        if not first and full:
            parts = full.split(None, 1)
            first = parts[0]
            last = parts[1] if len(parts) > 1 else ""
        if not first:
            first = attrs["email"].split("@")[0]
        attrs["resolved_first_name"] = first
        attrs["resolved_last_name"] = last
        return attrs


class AdminStaffResetPasswordRequestSerializer(serializers.Serializer[Any]):
    """Optional reason when tenant admin resets an employee's password."""

    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class AdminPaymentTransactionSerializer(serializers.Serializer[Any]):
    """ADM-PAY-001: Tenant-scoped payment transaction ledger item."""

    id = serializers.UUIDField()
    reference = serializers.CharField()
    tenantId = serializers.UUIDField()
    guestName = serializers.CharField()
    description = serializers.CharField()
    gateway = serializers.CharField()
    paymentMethod = serializers.CharField()
    method = serializers.CharField()
    methodDisplay = serializers.CharField()
    amountMinor = serializers.IntegerField()
    amount = serializers.FloatField()
    currency = serializers.CharField()
    status = serializers.CharField()
    displayStatus = serializers.CharField()
    bookingId = serializers.UUIDField(allow_null=True)
    orderId = serializers.UUIDField(allow_null=True)
    gatewayReference = serializers.CharField(allow_blank=True)
    phoneNumber = serializers.CharField(allow_blank=True)
    failureReason = serializers.CharField(allow_blank=True)
    refundReason = serializers.CharField(allow_blank=True)
    createdAt = serializers.DateTimeField()
    updatedAt = serializers.DateTimeField()
    version = serializers.IntegerField()


class AdminPaymentsSummarySerializer(serializers.Serializer[Any]):
    """ADM-PAY-001: Live database KPI aggregates for tenant payments."""

    currency = serializers.CharField()
    collectedMinor = serializers.IntegerField()
    succeededCount = serializers.IntegerField()
    pendingMinor = serializers.IntegerField()
    pendingCount = serializers.IntegerField()
    refundedMinor = serializers.IntegerField()
    refundedCount = serializers.IntegerField()
    failedCount = serializers.IntegerField()
    totalCount = serializers.IntegerField()
    successRate = serializers.FloatField()


class AdminPaymentsListResponseSerializer(serializers.Serializer[Any]):
    """ADM-PAY-001: Combined tenant payment list and KPI summary."""

    items = AdminPaymentTransactionSerializer(many=True)
    summary = AdminPaymentsSummarySerializer()


class AdminPaymentRefundRequestSerializer(serializers.Serializer[Any]):
    """ADM-PAY-002: Refund request payload."""

    reason = serializers.CharField(max_length=500, required=True, allow_blank=False)


class AdminPaymentRefundResponseSerializer(serializers.Serializer[Any]):
    """ADM-PAY-002: Updated transaction and refreshed tenant summary."""

    payment = AdminPaymentTransactionSerializer()
    summary = AdminPaymentsSummarySerializer()


class AdminGuestListItemSerializer(serializers.Serializer[Any]):
    """ADM-GST-001: Tenant-scoped guest CRM profile aggregated from members & bookings."""

    id = serializers.CharField()
    name = serializers.CharField()
    email = serializers.EmailField()
    phone = serializers.CharField(allow_blank=True)
    staysCount = serializers.IntegerField()
    stays = serializers.CharField()
    lifetimeValue = serializers.FloatField()
    currency = serializers.CharField()
    segment = serializers.CharField()
    nextVisit = serializers.CharField()
    nextVisitDetails = serializers.CharField(allow_blank=True)
    preferences = serializers.CharField(allow_blank=True)
    notes = serializers.CharField(allow_blank=True)
    createdAt = serializers.DateTimeField(allow_null=True)
