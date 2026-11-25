"""Tenants query selectors for database reads, config resolution, and platform directories."""

from typing import Any

from django.db.models import Q, QuerySet

from tenants.models import Domain, Plan, Tenant, TenantConfig
from tenants.theme import sanitize_color, sanitize_font_family


def resolve_tenant_from_domain(host: str) -> tuple[str, str] | None:
    """Resolves (tenant_id, status) from the verified Domain table."""
    domain_obj = Domain.objects.select_related("tenant").filter(host=host, is_verified=True).first()
    if domain_obj:
        return (str(domain_obj.tenant.id), domain_obj.tenant.status)
    return None


def is_valid_tenant_domain(host: str, tenant_id: str | None) -> bool:
    """Verifies that the given host is a verified domain belonging to the tenant."""
    if not tenant_id or not host:
        return False
    return Domain.objects.filter(
        tenant_id=tenant_id,
        host=host.lower(),
        is_verified=True,
    ).exists()


def has_tenant_capability(tenant_id: str, capability: str) -> bool:
    """Checks whether the tenant has the specified capability enabled."""
    config_obj = TenantConfig.objects.filter(tenant_id=tenant_id).first()
    if config_obj and isinstance(config_obj.config, dict):
        capabilities = config_obj.config.get("capabilities", [])
        return str(capability) in capabilities
    return False


def get_tenant_config_payload(tenant_id: str) -> dict[str, Any] | None:
    """Fetches full branding, business type, capabilities, and fulfillment for public config."""
    tenant = Tenant.objects.filter(id=tenant_id).first()
    if not tenant:
        return None

    config_obj = TenantConfig.objects.filter(tenant_id=tenant_id).first()
    raw_config = config_obj.config if config_obj and isinstance(config_obj.config, dict) else {}

    primary_domain = Domain.objects.filter(tenant_id=tenant_id, is_primary=True).first()
    if not primary_domain:
        primary_domain = Domain.objects.filter(tenant_id=tenant_id).first()

    return {
        "id": str(tenant.id),
        "name": tenant.name,
        "slug": tenant.slug,
        "businessType": tenant.business_type,
        "status": tenant.status,
        "subdomain": primary_domain.host if primary_domain else f"{tenant.slug}.getstarehe.com",
        "capabilities": raw_config.get("capabilities", []),
        "fulfillment": raw_config.get(
            "fulfillment",
            {"dineIn": True, "roomService": False, "takeaway": False, "delivery": False},
        ),
        "branding": raw_config.get(
            "branding",
            {
                "logoUrl": "",
                "faviconUrl": "",
                "heroTitle": tenant.name,
                "heroSubtitle": "Hospitality Elevated",
                "primaryColor": "#1b4d3e",
                "accentColor": "#c5a059",
            },
        ),
        "contact": raw_config.get(
            "contact",
            {
                "email": f"info@{tenant.slug}.com",
                "phone": "",
                "address": "Nairobi, Kenya",
            },
        ),
    }


def get_tenant_theme_payload(tenant_id: str) -> dict[str, Any] | None:
    """Fetches runtime CSS variables and typography tokens for public theme endpoint."""
    cfg = get_tenant_config_payload(tenant_id)
    if not cfg:
        return None

    branding = cfg.get("branding", {})
    primary = sanitize_color(branding.get("primaryColor"), "#1b4d3e")
    accent = sanitize_color(branding.get("accentColor"), "#c5a059")
    bg = sanitize_color(branding.get("backgroundColor"), "#fcfbf7")
    surface = sanitize_color(branding.get("surfaceColor"), "#ffffff")
    text = sanitize_color(branding.get("textColor"), "#1a1a1a")
    font = sanitize_font_family(branding.get("fontFamily"), "Inter, sans-serif")
    heading_font = sanitize_font_family(
        branding.get("headingFontFamily"), "Playfair Display, serif"
    )

    return {
        "primaryColor": primary,
        "accentColor": accent,
        "backgroundColor": bg,
        "surfaceColor": surface,
        "textColor": text,
        "fontFamily": font,
        "headingFontFamily": heading_font,
        "cssVariables": {
            "--color-primary": primary,
            "--color-accent": accent,
            "--color-bg": bg,
            "--color-surface": surface,
            "--color-text": text,
        },
    }


def list_platform_tenants_queryset(
    query: str | None = None,
    status_filter: str | None = None,
) -> QuerySet[Tenant]:
    """Retrieves filtered tenant directory for platform administration."""
    qs = Tenant.objects.prefetch_related("domains").all()

    if status_filter:
        qs = qs.filter(status=status_filter)

    if query:
        q_clean = query.strip()
        qs = qs.filter(Q(name__icontains=q_clean) | Q(slug__icontains=q_clean))

    return qs.order_by("-created_at")


def get_platform_tenant_by_id(tenant_id: str) -> Tenant | None:
    """Retrieves full tenant details for platform administration."""
    return Tenant.objects.prefetch_related("domains").filter(id=tenant_id).first()


def list_platform_plans_queryset() -> QuerySet[Plan]:
    """Retrieves all active platform subscription tiers."""
    return Plan.objects.all().order_by("monthly_price_minor")
