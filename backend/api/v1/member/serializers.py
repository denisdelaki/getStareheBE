"""Serializers for member portal endpoints (MBR-PRF-001, MBR-PRF-002)."""

import json
from typing import Any

from rest_framework import serializers

from core.errors.catalog import UnprocessableEntityError

ALLOWED_PREFERENCE_KEYS = {
    "pillow",
    "dietary",
    "roomLocation",
    "newspaper",
    "specialRequests",
}


class MemberPreferencesSerializer(serializers.Serializer[Any]):
    """Strictly validated schema for member stay preferences with 1024-byte size cap."""

    pillow = serializers.ChoiceField(
        choices=["soft", "medium", "firm", "feather", "hypoallergenic"],
        required=False,
    )
    dietary = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        max_length=10,
    )
    roomLocation = serializers.ChoiceField(
        choices=["high_floor", "low_floor", "away_from_elevator", "near_elevator", "quiet"],
        required=False,
    )
    newspaper = serializers.CharField(max_length=100, required=False, allow_blank=True)
    specialRequests = serializers.CharField(max_length=500, required=False, allow_blank=True)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict):
            raise UnprocessableEntityError(
                message="Preferences must be a key-value object.",
                field="preferences",
            )

        # Check total JSON payload byte size (max 1024 bytes)
        raw_size = len(json.dumps(data).encode("utf-8"))
        if raw_size > 1024:
            raise UnprocessableEntityError(
                message=f"Preferences size ({raw_size} bytes) exceeds maximum allowed 1024 bytes.",
                field="preferences",
            )

        # Reject unknown keys with 422
        unknown_keys = set(data.keys()) - ALLOWED_PREFERENCE_KEYS
        if unknown_keys:
            unknown_str = ", ".join(sorted(unknown_keys))
            raise UnprocessableEntityError(
                message=f"Unknown preference keys not permitted: {unknown_str}",
                field="preferences",
            )

        res: dict[str, Any] = super().to_internal_value(data)
        return res


class MemberProfileSerializer(serializers.Serializer[Any]):
    """MBR-PRF-001: Member profile representation."""

    id = serializers.UUIDField(read_only=True)
    email = serializers.EmailField(read_only=True)
    firstName = serializers.CharField(source="first_name")
    lastName = serializers.CharField(source="last_name")
    phone = serializers.CharField(allow_blank=True, allow_null=True)
    preferences = MemberPreferencesSerializer(default=dict)
    version = serializers.IntegerField(read_only=True)


class MemberProfileUpdateSerializer(serializers.Serializer[Any]):
    """MBR-PRF-002: Member profile update request."""

    firstName = serializers.CharField(source="first_name", required=False)
    lastName = serializers.CharField(source="last_name", required=False)
    phone = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    preferences = MemberPreferencesSerializer(required=False)


class MemberFavoriteSerializer(serializers.Serializer[Any]):
    """MEM-FAV-001 / MEM-FAV-002: Member saved favorite item representation."""

    id = serializers.UUIDField(read_only=True)
    category = serializers.CharField(max_length=50, default="stays")
    itemId = serializers.CharField(source="item_id", required=False, allow_blank=True, default="")
    title = serializers.CharField(max_length=255)
    subtitle = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    imageUrl = serializers.CharField(
        source="image_url", required=False, allow_blank=True, default=""
    )
    rate = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    link = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)


class MemberFavoriteCreateSerializer(serializers.Serializer[Any]):
    """MEM-FAV-002: Member favorite create payload."""

    category = serializers.CharField(max_length=50, default="stays")
    itemId = serializers.CharField(required=False, allow_blank=True, default="")
    title = serializers.CharField(max_length=255)
    subtitle = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    imageUrl = serializers.CharField(required=False, allow_blank=True, default="")
    rate = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    link = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)


class MemberNotificationSerializer(serializers.Serializer[Any]):
    """MBR-NTF-001 / MBR-NTF-002: Member in-app notification representation."""

    id = serializers.UUIDField(read_only=True)
    title = serializers.CharField(max_length=255)
    message = serializers.CharField()
    notificationType = serializers.CharField(source="notification_type")
    isRead = serializers.BooleanField(source="is_read")
    readAt = serializers.DateTimeField(source="read_at", allow_null=True)
    actionUrl = serializers.CharField(
        source="action_url", required=False, allow_blank=True, default=""
    )
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)


class MemberReferralSerializer(serializers.Serializer[Any]):
    """MBR-REF-001: Member referral program details."""

    referralCode = serializers.CharField(source="referral_code", read_only=True)
    referralUrl = serializers.CharField(read_only=True)
    totalReferred = serializers.IntegerField(source="total_referred", read_only=True)
    successfulBookings = serializers.IntegerField(source="successful_bookings", read_only=True)
    rewardBalanceMinor = serializers.IntegerField(source="reward_balance_minor", read_only=True)
    currency = serializers.CharField(read_only=True)


class MemberConsentSerializer(serializers.Serializer[Any]):
    """MBR-CNS-001: Member privacy & GDPR/DPA consent status."""

    marketingEmail = serializers.BooleanField(source="marketing_email")
    marketingSms = serializers.BooleanField(source="marketing_sms")
    thirdPartyAnalytics = serializers.BooleanField(source="third_party_analytics")
    essentialCookies = serializers.BooleanField(source="essential_cookies", read_only=True)
    consentHistory = serializers.ListField(source="consent_history", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)
    version = serializers.IntegerField(read_only=True)


class MemberConsentUpdateSerializer(serializers.Serializer[Any]):
    """MBR-CNS-001: Member privacy consent update request."""

    marketingEmail = serializers.BooleanField(source="marketing_email", required=False)
    marketingSms = serializers.BooleanField(source="marketing_sms", required=False)
    thirdPartyAnalytics = serializers.BooleanField(source="third_party_analytics", required=False)
