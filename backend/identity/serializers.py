"""Serializers for authentication endpoints."""

from typing import Any

from rest_framework import serializers


class LoginRequestSerializer(serializers.Serializer[Any]):
    identifier = serializers.CharField(max_length=255, required=True)
    password = serializers.CharField(max_length=128, required=True, write_only=True)


class MemberRegisterRequestSerializer(serializers.Serializer[Any]):
    first_name = serializers.CharField(max_length=150, required=True)
    last_name = serializers.CharField(max_length=150, required=True)
    email = serializers.EmailField(max_length=255, required=True)
    phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    password = serializers.CharField(max_length=128, required=True, write_only=True, min_length=12)
    marketing_consent = serializers.BooleanField(default=False)


class ChangePasswordRequestSerializer(serializers.Serializer[Any]):
    currentPassword = serializers.CharField(
        max_length=128, required=False, allow_blank=False, write_only=True
    )
    current_password = serializers.CharField(
        max_length=128, required=False, allow_blank=False, write_only=True
    )
    newPassword = serializers.CharField(
        max_length=128, required=False, allow_blank=False, write_only=True
    )
    new_password = serializers.CharField(
        max_length=128, required=False, allow_blank=False, write_only=True
    )

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        current = attrs.get("currentPassword") or attrs.get("current_password") or ""
        new = attrs.get("newPassword") or attrs.get("new_password") or ""
        errors: dict[str, list[str]] = {}
        if not current:
            errors["currentPassword"] = ["Current password is required."]
        if not new:
            errors["newPassword"] = ["New password is required."]
        if errors:
            raise serializers.ValidationError(errors)
        attrs["resolved_current"] = current
        attrs["resolved_new"] = new
        return attrs


class AuthUserResponseSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    phone = serializers.CharField(allow_null=True)
    audience = serializers.CharField()
    role = serializers.CharField(required=False, allow_blank=True)
    tenant_id = serializers.UUIDField(allow_null=True)
    must_change_password = serializers.BooleanField(required=False, default=False)
    mustChangePassword = serializers.BooleanField(required=False, default=False)


class AuthSessionResponseSerializer(serializers.Serializer[Any]):
    user = AuthUserResponseSerializer()
    idle_expires_at = serializers.DateTimeField()
    absolute_expires_at = serializers.DateTimeField()


class SocialStartSerializer(serializers.Serializer[Any]):
    provider = serializers.ChoiceField(choices=["google", "apple"], required=True)
    returnUrl = serializers.CharField(max_length=500, required=False, allow_blank=True)


class SocialStartResponseSerializer(serializers.Serializer[Any]):
    provider = serializers.ChoiceField(choices=["google", "apple"])
    authorizationUrl = serializers.URLField()


class SocialExchangeSerializer(serializers.Serializer[Any]):
    grantCode = serializers.CharField(max_length=255, required=False, allow_blank=False)
    code = serializers.CharField(max_length=255, required=False, allow_blank=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        grant = (attrs.get("grantCode") or attrs.get("code") or "").strip()
        if not grant:
            raise serializers.ValidationError({"grantCode": ["Grant code is required."]})
        attrs["resolved_grant"] = grant
        return attrs
