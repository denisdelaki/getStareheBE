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


class AuthUserResponseSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    phone = serializers.CharField(allow_null=True)
    audience = serializers.CharField()
    tenant_id = serializers.UUIDField(allow_null=True)


class AuthSessionResponseSerializer(serializers.Serializer[Any]):
    user = AuthUserResponseSerializer()
    idle_expires_at = serializers.DateTimeField()
    absolute_expires_at = serializers.DateTimeField()
