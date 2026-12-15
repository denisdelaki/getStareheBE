"""Tenants query selectors for database reads, config resolution, and platform directories."""

import uuid
from typing import Any

from django.conf import settings
from django.db.models import Q, QuerySet

from tenants.models import Domain, Plan, Tenant, TenantConfig
from tenants.theme import sanitize_color, sanitize_font_family


def get_tenant_app_urls(tenant: Tenant) -> dict[str, str]:
    """
    Returns per-app clickable URLs for a tenant (public-site, member-portal, admin-dashboard):
    - When `TENANT_ID_ROUTING_ENABLED=True` (dev default):
      - public: `http://localhost:4200/t/<tenantId>`
      - member: `http://localhost:4201/t/<tenantId>`
      - admin:  `http://localhost:4202/t/<tenantId>`
    - When `TENANT_DEV_DOMAIN_ENABLED=True` (subdomain dev mode):
      - public/member/admin on `http://<slug>.localhost:<port>`
    - Otherwise (production/test):
      - `https://<primary_host>` (and `/member`, `/admin`)
    """
    id_routing = bool(getattr(settings, "TENANT_ID_ROUTING_ENABLED", False))
    path_prefix = str(getattr(settings, "TENANT_PATH_PREFIX", "/t")).rstrip("/")

    if id_routing:
        public_base = str(
            getattr(settings, "TENANT_DEV_PUBLIC_BASE_URL", "http://localhost:4200")
        ).rstrip("/")
        member_base = str(
            getattr(settings, "TENANT_DEV_MEMBER_BASE_URL", "http://localhost:4201")
        ).rstrip("/")
        admin_base = str(
            getattr(settings, "TENANT_DEV_ADMIN_BASE_URL", "http://localhost:4202")
        ).rstrip("/")
        tenant_path = f"{path_prefix}/{tenant.id}"
        return {
            "public": f"{public_base}{tenant_path}",
            "member": f"{member_base}{tenant_path}",
            "admin": f"{admin_base}{tenant_path}",
        }

    dev_enabled = bool(getattr(settings, "TENANT_DEV_DOMAIN_ENABLED", False))
    dev_base_domain = str(getattr(settings, "TENANT_DEV_BASE_DOMAIN", "localhost")).strip().lower()
    dev_scheme = str(getattr(settings, "TENANT_DEV_SCHEME", "http"))
    domains = list(tenant.domains.all())

    if dev_enabled:
        dev_domain = next(
            (d for d in domains if d.host.lower().endswith(f".{dev_base_domain}")),
            None,
        )
        host = dev_domain.host if dev_domain else f"{tenant.slug}.{dev_base_domain}"
        dev_port = getattr(settings, "TENANT_DEV_PORT", 4200)
        public_url = f"{dev_scheme}://{host}:{dev_port}" if dev_port else f"{dev_scheme}://{host}"
        return {
            "public": public_url,
            "member": f"{dev_scheme}://{host}:4201",
            "admin": f"{dev_scheme}://{host}:4202",
        }

    primary = next((d for d in domains if d.is_primary), None) or (domains[0] if domains else None)
    base_domain = str(getattr(settings, "TENANT_BASE_DOMAIN", "getstarehe.com")).strip().lower()
    host = primary.host if primary else f"{tenant.slug}.{base_domain}"
    return {
        "public": f"https://{host}",
        "member": f"https://{host}/member",
        "admin": f"https://{host}/admin",
    }


def get_tenant_display_host(tenant: Tenant) -> str:
    """
    Returns the canonical display host/link path for a tenant:
    - When `TENANT_ID_ROUTING_ENABLED=True`, returns `localhost:4200/t/<tenantId>`.
    - When `TENANT_DEV_DOMAIN_ENABLED=True`, returns `<slug>.localhost:4200`.
    - In production/test, returns the primary verified host (e.g. `hotela.getstarehe.com`).
    """
    if bool(getattr(settings, "TENANT_ID_ROUTING_ENABLED", False)):
        public_url = get_tenant_app_urls(tenant)["public"]
        return public_url.replace("https://", "").replace("http://", "")

    dev_enabled = bool(getattr(settings, "TENANT_DEV_DOMAIN_ENABLED", False))
    dev_base_domain = str(getattr(settings, "TENANT_DEV_BASE_DOMAIN", "localhost")).strip().lower()
    dev_port = getattr(settings, "TENANT_DEV_PORT", 4200)

    domains = list(tenant.domains.all())
    if dev_enabled:
        dev_domain = next(
            (d for d in domains if d.host.lower().endswith(f".{dev_base_domain}")),
            None,
        )
        host = dev_domain.host if dev_domain else f"{tenant.slug}.{dev_base_domain}"
        return f"{host}:{dev_port}" if dev_port else host

    primary = next((d for d in domains if d.is_primary), None) or (domains[0] if domains else None)
    base_domain = str(getattr(settings, "TENANT_BASE_DOMAIN", "getstarehe.com")).strip().lower()
    return primary.host if primary else f"{tenant.slug}.{base_domain}"


def get_tenant_public_url(tenant: Tenant) -> str:
    """Returns the clickable public-site URL for this tenant."""
    return get_tenant_app_urls(tenant)["public"]


def resolve_tenant_from_identifier(identifier: str) -> tuple[str, str] | None:
    """Resolves (tenant_id, status) from a Tenant UUID or slug."""
    cleaned = (identifier or "").strip()
    if not cleaned:
        return None
    try:
        parsed_uuid = uuid.UUID(cleaned)
    except ValueError:
        parsed_uuid = None

    if parsed_uuid is not None:
        tenant = Tenant.objects.filter(id=parsed_uuid).first()
    else:
        tenant = Tenant.objects.filter(slug=cleaned.lower()).first()

    if tenant:
        return (str(tenant.id), tenant.status)
    return None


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
        "urls": get_tenant_app_urls(tenant),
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
    qs = Tenant.objects.select_related("config", "subscription__plan").prefetch_related("domains")

    if status_filter:
        qs = qs.filter(status=status_filter)

    if query:
        q_clean = query.strip()
        qs = qs.filter(Q(name__icontains=q_clean) | Q(slug__icontains=q_clean))

    return qs.order_by("-created_at")


def get_platform_tenant_by_id(tenant_id: str) -> Tenant | None:
    """Retrieves full tenant details for platform administration."""
    return (
        Tenant.objects.select_related("config", "subscription__plan")
        .prefetch_related("domains")
        .filter(id=tenant_id)
        .first()
    )


def list_platform_plans_queryset() -> QuerySet[Plan]:
    """Retrieves all active platform subscription tiers."""
    return Plan.objects.all().order_by("monthly_price_minor")
