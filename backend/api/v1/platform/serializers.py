"""Serializers for platform administration and control plane endpoints."""

from typing import Any

from rest_framework import serializers


class PlatformTenantItemSerializer(serializers.Serializer[Any]):
    """Tenant summary item for platform tenant directory (PLT-TEN-001)."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    subdomain = serializers.SerializerMethodField()
    country = serializers.CharField(default="KE")
    propertyType = serializers.SerializerMethodField()
    isDiningOnly = serializers.SerializerMethodField()
    roomsCount = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    priceDisplay = serializers.SerializerMethodField()
    status = serializers.CharField()
    features = serializers.SerializerMethodField()

    def get_subdomain(self, obj: Any) -> str:
        if isinstance(obj, dict):
            return str(obj.get("subdomain", ""))
        domain = obj.domains.filter(is_primary=True).first() or obj.domains.first()
        return domain.host if domain else f"{obj.slug}.getstarehe.com"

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
        return 0

    def get_plan(self, obj: Any) -> str:
        return "Growth"

    def get_priceDisplay(self, obj: Any) -> str:
        return "KES 15,000/mo"

    def get_features(self, obj: Any) -> list[str]:
        cfg = obj.get("config") if isinstance(obj, dict) else getattr(obj, "config", None)
        if cfg and hasattr(cfg, "config") and isinstance(cfg.config, dict):
            return list(cfg.config.get("capabilities", []))
        if isinstance(cfg, dict):
            return list(cfg.get("capabilities", []))
        return []


class PlatformTenantDetailSerializer(serializers.Serializer[Any]):
    """Full tenant profile for platform administration (PLT-TEN-002)."""

    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.CharField()
    businessType = serializers.CharField(source="business_type")
    status = serializers.CharField()
    subdomain = serializers.SerializerMethodField()
    domains = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at")
    updatedAt = serializers.DateTimeField(source="updated_at")

    def get_subdomain(self, obj: Any) -> str:
        domain = obj.domains.filter(is_primary=True).first() or obj.domains.first()
        return domain.host if domain else f"{obj.slug}.getstarehe.com"

    def get_domains(self, obj: Any) -> list[dict[str, Any]]:
        return [
            {
                "id": str(d.id),
                "host": d.host,
                "kind": d.kind,
                "isVerified": d.is_verified,
                "isPrimary": d.is_primary,
            }
            for d in obj.domains.all()
        ]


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
