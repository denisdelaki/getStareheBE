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
