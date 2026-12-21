"""Serializers for platform administration and control plane endpoints."""

from typing import Any

from rest_framework import serializers

from tenants.capabilities import TenantCapability
from tenants.selectors import (
    get_tenant_app_urls,
    get_tenant_display_host,
    get_tenant_public_url,
)


class PlatformTenantCreateRequestSerializer(serializers.Serializer[Any]):
    """Request payload for creating a new tenant organization (POST /api/v1/platform/tenants)."""

    name = serializers.CharField(max_length=255, required=False, allow_blank=False)
    hotelName = serializers.CharField(max_length=255, required=False, allow_blank=False)
    slug = serializers.CharField(max_length=63, required=False, allow_blank=True)
    subdomain = serializers.CharField(max_length=255, required=False, allow_blank=True)
    businessType = serializers.CharField(max_length=64, required=False, allow_blank=True)
    business_type = serializers.CharField(max_length=64, required=False, allow_blank=True)
    propertyType = serializers.CharField(max_length=64, required=False, allow_blank=True)
    isDiningOnly = serializers.BooleanField(required=False)
    is_dining_only = serializers.BooleanField(required=False)
    country = serializers.CharField(max_length=64, required=False, default="KE")
    roomsCount = serializers.IntegerField(min_value=0, required=False)
    numberOfRooms = serializers.IntegerField(min_value=0, required=False)
    plan = serializers.CharField(max_length=64, required=False, allow_blank=True)
    planSlug = serializers.CharField(max_length=64, required=False, allow_blank=True)
    features = serializers.ListField(
        child=serializers.CharField(max_length=64),
        required=False,
    )
    capabilities = serializers.ListField(
        child=serializers.CharField(max_length=64),
        required=False,
    )
    fulfillment = serializers.DictField(
        child=serializers.BooleanField(),
        required=False,
    )
    ownerEmail = serializers.EmailField(required=False, allow_blank=True)
    owner_email = serializers.EmailField(required=False, allow_blank=True)
    status = serializers.ChoiceField(
        choices=["active", "onboarding", "draft", "provisioning"],
        required=False,
        default="active",
    )
    branding = serializers.DictField(required=False)
    contact = serializers.DictField(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        resolved_name = (attrs.get("name") or attrs.get("hotelName") or "").strip()
        if not resolved_name:
            raise serializers.ValidationError({"name": ["Tenant name is required."]})
        attrs["resolved_name"] = resolved_name
        return attrs


class PlatformTenantCapabilitiesSerializer(serializers.Serializer[Any]):
    capabilities = serializers.ListField(
        child=serializers.ChoiceField(choices=TenantCapability.values()),
        allow_empty=True,
    )
    expectedCapabilities = serializers.ListField(
        child=serializers.CharField(max_length=64), allow_empty=True
    )
    reason = serializers.CharField(min_length=5, max_length=1000, trim_whitespace=True)

    def validate_capabilities(self, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise serializers.ValidationError("Duplicate capabilities are not allowed.")
        return value


class PlatformTenantCapabilitiesResponseSerializer(serializers.Serializer[Any]):
    capabilities = serializers.ListField(child=serializers.CharField())


class PlatformTenantItemSerializer(serializers.Serializer[Any]):
    """Tenant summary item for platform tenant directory (PLT-TEN-001)."""

    id = serializers.UUIDField(read_only=True)
    tenantId = serializers.UUIDField(source="id", read_only=True)
    name = serializers.CharField()
    slug = serializers.CharField()
    subdomain = serializers.SerializerMethodField()
    url = serializers.SerializerMethodField()
    publicUrl = serializers.SerializerMethodField()
    memberUrl = serializers.SerializerMethodField()
    adminUrl = serializers.SerializerMethodField()
    links = serializers.SerializerMethodField()
    country = serializers.SerializerMethodField()
    propertyType = serializers.SerializerMethodField()
    isDiningOnly = serializers.SerializerMethodField()
    roomsCount = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    priceDisplay = serializers.SerializerMethodField()
    status = serializers.CharField()
    features = serializers.SerializerMethodField()

    def _get_config_dict(self, obj: Any) -> dict[str, Any]:
        cfg = obj.get("config") if isinstance(obj, dict) else getattr(obj, "config", None)
        if cfg and hasattr(cfg, "config") and isinstance(cfg.config, dict):
            return dict(cfg.config)
        if isinstance(cfg, dict):
            return dict(cfg)
        return {}

    def get_subdomain(self, obj: Any) -> str:
        if isinstance(obj, dict):
            return str(obj.get("subdomain", ""))
        return get_tenant_display_host(obj)

    def get_url(self, obj: Any) -> str:
        if isinstance(obj, dict):
            return str(obj.get("url", ""))
        return get_tenant_public_url(obj)

    def get_publicUrl(self, obj: Any) -> str:
        return self.get_url(obj)

    def get_memberUrl(self, obj: Any) -> str:
        if isinstance(obj, dict):
            return str(obj.get("memberUrl", ""))
        return get_tenant_app_urls(obj)["member"]

    def get_adminUrl(self, obj: Any) -> str:
        if isinstance(obj, dict):
            return str(obj.get("adminUrl", ""))
        return get_tenant_app_urls(obj)["admin"]

    def get_links(self, obj: Any) -> dict[str, str]:
        if isinstance(obj, dict):
            return dict(obj.get("links", {}))
        return get_tenant_app_urls(obj)

    def get_country(self, obj: Any) -> str:
        cfg = self._get_config_dict(obj)
        return str(cfg.get("country") or (obj.get("country") if isinstance(obj, dict) else "KE"))

    def get_propertyType(self, obj: Any) -> str:
        if isinstance(obj, dict):
            return str(obj.get("business_type", "hotel"))
        return str(getattr(obj, "business_type", "hotel"))

    def get_isDiningOnly(self, obj: Any) -> bool:
        if isinstance(obj, dict):
            b_type = obj.get("business_type")
        else:
            b_type = getattr(obj, "business_type", None)
        return bool(b_type in ["dining", "dining_only"])

    def get_roomsCount(self, obj: Any) -> int:
        cfg = self._get_config_dict(obj)
        raw = cfg.get("roomsCount")
        if isinstance(raw, int):
            return raw
        return 0

    def get_plan(self, obj: Any) -> str:
        subscription = getattr(obj, "subscription", None)
        if subscription and getattr(subscription, "plan", None):
            return str(subscription.plan.name)
        return "Growth"

    def get_priceDisplay(self, obj: Any) -> str:
        subscription = getattr(obj, "subscription", None)
        if subscription and getattr(subscription, "plan", None):
            plan = subscription.plan
            major = plan.monthly_price_minor // 100
            return f"{plan.currency} {major:,}/mo"
        return "KES 15,000/mo"

    def get_features(self, obj: Any) -> list[str]:
        cfg = self._get_config_dict(obj)
        return list(cfg.get("capabilities", []))


class PlatformTenantDetailSerializer(serializers.Serializer[Any]):
    """Full tenant profile for platform administration (PLT-TEN-002)."""

    id = serializers.UUIDField(read_only=True)
    tenantId = serializers.UUIDField(source="id", read_only=True)
    name = serializers.CharField()
    slug = serializers.CharField()
    businessType = serializers.CharField(source="business_type")
    status = serializers.CharField()
    subdomain = serializers.SerializerMethodField()
    url = serializers.SerializerMethodField()
    publicUrl = serializers.SerializerMethodField()
    memberUrl = serializers.SerializerMethodField()
    adminUrl = serializers.SerializerMethodField()
    links = serializers.SerializerMethodField()
    domains = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    def get_subdomain(self, obj: Any) -> str:
        return get_tenant_display_host(obj)

    def get_url(self, obj: Any) -> str:
        return get_tenant_public_url(obj)

    def get_publicUrl(self, obj: Any) -> str:
        return get_tenant_public_url(obj)

    def get_memberUrl(self, obj: Any) -> str:
        return get_tenant_app_urls(obj)["member"]

    def get_adminUrl(self, obj: Any) -> str:
        return get_tenant_app_urls(obj)["admin"]

    def get_links(self, obj: Any) -> dict[str, str]:
        return get_tenant_app_urls(obj)

    def get_domains(self, obj: Any) -> list[dict[str, Any]]:
        from django.conf import settings

        dev_enabled = bool(getattr(settings, "TENANT_DEV_DOMAIN_ENABLED", False))
        dev_base_domain = str(getattr(settings, "TENANT_DEV_BASE_DOMAIN", "localhost")).lower()
        dev_port = getattr(settings, "TENANT_DEV_PORT", 4200)
        dev_scheme = str(getattr(settings, "TENANT_DEV_SCHEME", "http"))

        results: list[dict[str, Any]] = []
        for d in obj.domains.all():
            is_dev_host = d.host.lower().endswith(f".{dev_base_domain}")
            if dev_enabled and is_dev_host:
                domain_url = (
                    f"{dev_scheme}://{d.host}:{dev_port}"
                    if dev_port
                    else f"{dev_scheme}://{d.host}"
                )
            else:
                domain_url = f"https://{d.host}"
            results.append(
                {
                    "id": str(d.id),
                    "host": d.host,
                    "url": domain_url,
                    "kind": d.kind,
                    "isVerified": d.is_verified,
                    "isPrimary": d.is_primary,
                }
            )
        return results


class PlatformTenantStatusUpdateRequestSerializer(serializers.Serializer[Any]):
    """Request payload for updating tenant status (PLT-TEN-003)."""

    status = serializers.ChoiceField(
        choices=["active", "suspended", "onboarding", "past_due", "cancelled"]
    )
    reason = serializers.CharField(min_length=5, max_length=1000)


class PlatformTenantStatusUpdateResponseSerializer(serializers.Serializer[Any]):
    """Response payload for updated tenant status (PLT-TEN-003)."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    status = serializers.CharField()
    updatedAt = serializers.DateTimeField(source="updated_at")
    auditEventId = serializers.CharField()


class PlatformPlanSerializer(serializers.Serializer[Any]):
    """Platform subscription tier serializer (PLT-PLN-001)."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    monthlyPriceMinor = serializers.IntegerField(source="monthly_price_minor")
    currency = serializers.CharField()
    maxRooms = serializers.IntegerField(source="max_rooms", allow_null=True)
    features = serializers.ListField(child=serializers.CharField())


class TemporaryCredentialsSerializer(serializers.Serializer[Any]):
    """Autogenerated temporary credentials payload (expires in 1 hour, forces change on login)."""

    userId = serializers.UUIDField()
    email = serializers.EmailField()
    temporaryPassword = serializers.CharField()
    expiresAt = serializers.DateTimeField()
    mustChangePassword = serializers.BooleanField(default=True)


class PlatformAdminPasswordResetRequestSerializer(serializers.Serializer[Any]):
    """Optional audit reason for platform superadmin resetting a tenant admin's password."""

    reason = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
