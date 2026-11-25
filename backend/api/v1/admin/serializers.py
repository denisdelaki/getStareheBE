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
