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
    urls = serializers.DictField(child=serializers.CharField(), required=False)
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


ROOM_STATUS_DISPLAY: dict[str, str] = {
    "available": "Available",
    "occupied": "Occupied",
    "cleaning": "Cleaning",
    "maintenance": "Maintenance",
    "out_of_order": "Out of Order",
}


def format_room_unit_image_urls(room: Any) -> list[str]:
    raw_images = getattr(room, "images", None) or []
    if not isinstance(raw_images, list):
        return []
    urls: list[str] = []
    version = getattr(room, "version", 1)
    for idx, img in enumerate(raw_images):
        if not isinstance(img, str) or not img:
            continue
        if img.startswith("data:image/"):
            urls.append(
                f"/api/v1/public/rooms/units/{room.id}/images/{idx}?tenantId={room.tenant_id}&v={version}"
            )
        else:
            urls.append(img)
    return urls


def format_room_type_image_urls(obj: Any, include_unit_images: bool = True) -> list[str]:
    raw_images = getattr(obj, "images", None) or []
    urls: list[str] = []
    version = getattr(obj, "version", 1)
    if isinstance(raw_images, list):
        for idx, img in enumerate(raw_images):
            if not isinstance(img, str) or not img:
                continue
            if img.startswith("data:image/"):
                urls.append(
                    f"/api/v1/public/rooms/types/{obj.id}/images/{idx}?tenantId={obj.tenant_id}&v={version}"
                )
            else:
                urls.append(img)

    if include_unit_images and hasattr(obj, "rooms"):
        for unit in obj.rooms.all():
            for u_url in format_room_unit_image_urls(unit):
                if u_url not in urls:
                    urls.append(u_url)
    return urls


def summarize_room_type_status(obj: Any) -> dict[str, Any]:
    units = list(obj.rooms.all()) if hasattr(obj, "rooms") else []
    total_units = len(units)
    available_units = sum(1 for r in units if r.status == "available")
    occupied_units = sum(1 for r in units if r.status == "occupied")
    cleaning_units = sum(1 for r in units if r.status == "cleaning")

    if total_units == 0:
        current_status = "available" if getattr(obj, "is_published", True) else "out_of_order"
    elif available_units > 0:
        current_status = "available"
    elif occupied_units > 0:
        current_status = "occupied"
    elif cleaning_units > 0:
        current_status = "cleaning"
    elif all(r.status == "out_of_order" for r in units):
        current_status = "out_of_order"
    else:
        current_status = "maintenance"

    return {
        "status": current_status,
        "statusDisplay": ROOM_STATUS_DISPLAY.get(
            current_status, current_status.replace("_", " ").title()
        ),
        "availableUnits": available_units,
        "occupiedUnits": occupied_units,
        "totalUnits": total_units,
        "rooms": [
            {
                "id": str(r.id),
                "roomNumber": r.room_number,
                "floor": r.floor,
                "status": r.status,
                "statusDisplay": ROOM_STATUS_DISPLAY.get(
                    r.status, r.status.replace("_", " ").title()
                ),
                "images": format_room_unit_image_urls(r),
            }
            for r in units
        ],
    }


class PublicRoomListItemSerializer(serializers.Serializer[Any]):
    """PUB-CAT-001: Room Type item in public catalog directory, including live room status."""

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
    rooms = serializers.SerializerMethodField()

    def _summary(self, obj: Any) -> dict[str, Any]:
        cache_attr = "_cached_status_summary"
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
        return format_room_type_image_urls(obj, include_unit_images=True)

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

    def get_rooms(self, obj: Any) -> list[dict[str, Any]]:
        return list(self._summary(obj)["rooms"])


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


class PublicStayPricingSerializer(serializers.Serializer[Any]):
    """Standardized stay pricing breakdown (Known Problem 1)."""

    nightlyRateMinor = serializers.IntegerField()
    nights = serializers.IntegerField()
    roomTotalMinor = serializers.IntegerField()
    addOnsTotalMinor = serializers.IntegerField()
    taxMinor = serializers.IntegerField()
    totalAmountMinor = serializers.IntegerField()
    currency = serializers.CharField()
    displayTotal = serializers.CharField()


class PublicBookingGuestsInputSerializer(serializers.Serializer[Any]):
    adults = serializers.IntegerField(default=1, min_value=1)
    children = serializers.IntegerField(default=0, min_value=0)


class PublicBookingQuoteInputSerializer(serializers.Serializer[Any]):
    """PUB-BKG-001: Input for calculating stay quotation."""

    roomSlug = serializers.CharField(source="room_slug")
    checkIn = serializers.DateField(source="check_in")
    checkOut = serializers.DateField(source="check_out")
    guests = PublicBookingGuestsInputSerializer(required=False, default=dict)
    addOns = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
        source="add_ons",
    )


class PublicBookingQuoteOutputSerializer(serializers.Serializer[Any]):
    """PUB-BKG-001: Authoritative stay quotation response."""

    roomTitle = serializers.CharField()
    roomSlug = serializers.CharField()
    checkIn = serializers.CharField()
    checkOut = serializers.CharField()
    datesDisplay = serializers.CharField()
    nights = serializers.IntegerField()
    guests = serializers.DictField()
    pricing = PublicStayPricingSerializer()


class PublicGuestDetailsSerializer(serializers.Serializer[Any]):
    firstName = serializers.CharField(source="first_name", max_length=100)
    lastName = serializers.CharField(source="last_name", max_length=100)
    email = serializers.EmailField()
    phone = serializers.CharField(required=False, allow_blank=True, default="", max_length=50)
    specialRequests = serializers.CharField(
        source="special_requests",
        required=False,
        allow_blank=True,
        default="",
    )


class PublicBookingCreateSerializer(serializers.Serializer[Any]):
    """PUB-BKG-002: Guest stay reservation hold/booking request."""

    roomSlug = serializers.CharField(source="room_slug")
    checkIn = serializers.DateField(source="check_in")
    checkOut = serializers.DateField(source="check_out")
    guests = PublicBookingGuestsInputSerializer(required=False, default=dict)
    guestDetails = PublicGuestDetailsSerializer(source="guest_details")
    addOns = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
        source="add_ons",
    )
    payment = serializers.DictField(required=False, default=dict)


class PublicBookingDetailSerializer(serializers.Serializer[Any]):
    """PUB-BKG-002 & PUB-BKG-003: Confirmed booking summary."""

    reference = serializers.CharField()
    accessToken = serializers.CharField(source="access_token")
    status = serializers.CharField()
    roomTitle = serializers.CharField(source="room_title")
    roomSlug = serializers.CharField(source="room_slug")
    checkIn = serializers.DateField(source="check_in")
    checkOut = serializers.DateField(source="check_out")
    datesDisplay = serializers.SerializerMethodField()
    nights = serializers.IntegerField()
    guests = serializers.SerializerMethodField()
    pricing = serializers.SerializerMethodField()
    calendarInviteUrl = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at")
    version = serializers.IntegerField()

    def get_datesDisplay(self, obj: Any) -> str:
        check_in = getattr(obj, "check_in", None)
        check_out = getattr(obj, "check_out", None)
        if not check_in or not check_out:
            return ""
        return f"{check_in.strftime('%d %b %Y')} – {check_out.strftime('%d %b %Y')}"

    def get_guests(self, obj: Any) -> dict[str, Any]:
        adults = getattr(obj, "adults", 1)
        children = getattr(obj, "children", 0)
        display = f"{adults} adults" if children == 0 else f"{adults} adults, {children} children"
        return {"adults": adults, "children": children, "display": display}

    def get_pricing(self, obj: Any) -> dict[str, Any]:
        total = getattr(obj, "total_minor", 0)
        currency = getattr(obj, "currency", "KES")
        return {
            "nightlyRateMinor": getattr(obj, "nightly_rate_minor", 0),
            "nights": getattr(obj, "nights", 1),
            "roomTotalMinor": getattr(obj, "room_total_minor", 0),
            "addOnsTotalMinor": getattr(obj, "add_ons_total_minor", 0),
            "taxMinor": getattr(obj, "tax_minor", 0),
            "totalAmountMinor": total,
            "currency": currency,
            "displayTotal": f"{currency} {total / 100:,.0f}",
        }

    def get_calendarInviteUrl(self, obj: Any) -> str:
        ref = getattr(obj, "reference", "")
        return f"/api/v1/public/bookings/{ref}/calendar.ics"


class PublicTableReservationCreateSerializer(serializers.Serializer[Any]):
    """PUB-DIN-004: Guest table reservation booking payload."""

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


class PublicTableReservationDetailSerializer(serializers.Serializer[Any]):
    """PUB-DIN-004: Confirmed dining table reservation details."""

    id = serializers.UUIDField()
    reference = serializers.CharField()
    accessToken = serializers.CharField(source="access_token")
    status = serializers.CharField()
    reservationDate = serializers.DateField(source="reservation_date")
    slot = serializers.CharField()
    partySize = serializers.IntegerField(source="party_size")
    seatingArea = serializers.CharField(source="seating_area")
    tableNumber = serializers.SerializerMethodField()
    customerName = serializers.CharField(source="customer_name")
    createdAt = serializers.DateTimeField(source="created_at")
    version = serializers.IntegerField()

    def get_tableNumber(self, obj: Any) -> str:
        table = getattr(obj, "table", None)
        return str(table.table_number) if table else ""


class PublicExperienceSerializer(serializers.Serializer[Any]):
    """PUB-EXP-001 & PUB-EXP-002: Curated experiences and retreat activities."""

    id = serializers.UUIDField()
    slug = serializers.CharField()
    title = serializers.CharField(source="name")
    category = serializers.CharField()
    tag = serializers.CharField()
    headline = serializers.CharField()
    description = serializers.CharField()
    fullDescription = serializers.CharField(source="full_description")
    duration = serializers.CharField()
    priceKes = serializers.SerializerMethodField()
    priceDisplay = serializers.SerializerMethodField()
    imageUrl = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()
    imageAlt = serializers.SerializerMethodField()
    inclusions = serializers.ListField(child=serializers.CharField())
    schedule = serializers.CharField()
    location = serializers.CharField()

    def get_images(self, obj: Any) -> list[str]:
        urls = [
            f"/api/v1/public/experiences/{obj.id}/images/{index}?tenantId={obj.tenant_id}"
            for index in range(obj.image_count)
        ]
        if obj.image_url and obj.image_url not in urls:
            urls.append(obj.image_url)
        return urls

    def get_imageUrl(self, obj: Any) -> str:
        photos = self.get_images(obj)
        return photos[0] if photos else ""

    def get_imageAlt(self, obj: Any) -> str:
        return str(obj.image_alt or obj.name) if obj.image_count or obj.image_url else ""

    def get_priceKes(self, obj: Any) -> int:
        return int(obj.base_price_minor // 100) if obj.base_price_minor else 0

    def get_priceDisplay(self, obj: Any) -> str:
        if obj.price_display:
            return str(obj.price_display)
        kes = int(obj.base_price_minor // 100) if obj.base_price_minor else 0
        return f"KES {kes:,}"


class PublicPaymentInitiateRequestSerializer(serializers.Serializer[Any]):
    """PUB-PAY-001: Initiate payment checkout intent."""

    bookingId = serializers.UUIDField(required=False, allow_null=True, default=None)
    orderId = serializers.UUIDField(required=False, allow_null=True, default=None)
    method = serializers.ChoiceField(choices=["mpesa", "card", "mpesa_stk"], default="mpesa")
    phoneNumber = serializers.CharField(
        source="phone_number", required=False, allow_blank=True, default="", max_length=50
    )
    returnUrl = serializers.CharField(
        source="return_url", required=False, allow_blank=True, default="", max_length=500
    )


class PublicPaymentInitiateResponseSerializer(serializers.Serializer[Any]):
    """PUB-PAY-001: Initiated payment checkout intent response."""

    paymentId = serializers.UUIDField(source="id")
    reference = serializers.CharField()
    status = serializers.CharField()
    amountMinor = serializers.IntegerField(source="amount_minor")
    currency = serializers.CharField()
    gateway = serializers.CharField()
    paymentMethod = serializers.CharField(source="payment_method")
    gatewayReference = serializers.CharField(source="gateway_reference")
    checkoutInstructions = serializers.SerializerMethodField()

    def get_checkoutInstructions(self, obj: Any) -> str:
        method = getattr(obj, "payment_method", "mpesa")
        if "mpesa" in method.lower():
            phone = getattr(obj, "phone_number", "")
            return f"STK push prompt sent to {phone}. Please enter your M-Pesa PIN."
        return "Redirect to Card 3D-Secure payment gateway."


class PublicPaymentStatusResponseSerializer(serializers.Serializer[Any]):
    """PUB-PAY-002: Poll payment transaction status."""

    paymentId = serializers.UUIDField(source="id")
    reference = serializers.CharField()
    status = serializers.CharField()
    amountMinor = serializers.IntegerField(source="amount_minor")
    currency = serializers.CharField()
    isCompleted = serializers.SerializerMethodField()
    failureReason = serializers.CharField(source="failure_reason", allow_blank=True)

    def get_isCompleted(self, obj: Any) -> bool:
        return bool(obj.status in ["succeeded", "failed", "cancelled", "refunded"])
