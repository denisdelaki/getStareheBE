"""Tenants domain services managing tenant provisioning, config, and status transitions."""

import logging
import re
import secrets
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils.text import slugify

from core.audit.services import record_audit_event
from core.errors.catalog import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    ValidationError,
)
from core.outbox.services import enqueue_outbox_message
from tenants.capabilities import TenantCapability
from tenants.models import Domain, Plan, Subscription, Tenant, TenantConfig
from tenants.validators import validate_tenant_config_payload

logger = logging.getLogger("starehe.tenants")

DOMAIN_CACHE_PREFIX = "starehe:domain:"
TENANT_CONFIG_CACHE_PREFIX = "starehe:tenant_config:"
TENANT_THEME_CACHE_PREFIX = "starehe:tenant_theme:"


def update_tenant_capabilities(
    tenant_id: str,
    capabilities: list[str],
    expected_capabilities: list[str],
    reason: str,
    user_id: str,
) -> list[str]:
    """Persist validated capability changes and their audit record atomically."""
    with transaction.atomic():
        tenant = Tenant.objects.filter(id=tenant_id).first()
        if not tenant:
            raise NotFoundError("Tenant not found.")
        config = TenantConfig.objects.select_for_update().filter(tenant_id=tenant_id).first()
        if not config:
            raise NotFoundError("Tenant configuration not found.")
        old_capabilities = config.config.get("capabilities", [])
        if set(old_capabilities) != set(expected_capabilities):
            raise ConflictError(
                "Capabilities changed since this page was loaded. Refresh and retry."
            )
        new_config = {**config.config, "capabilities": capabilities}
        try:
            validate_tenant_config_payload(tenant.business_type, new_config)
        except DjangoValidationError as exc:
            raise ValidationError(" ".join(exc.messages)) from exc
        config.config = new_config
        config.version += 1
        config.save()
        record_audit_event(
            action="tenant.capabilities_changed",
            resource_type="Tenant",
            resource_id=str(tenant.id),
            changes={"capabilities": [old_capabilities, capabilities], "reason": reason},
            tenant_id=str(tenant.id),
            user_id=user_id,
            audience="platform",
        )

        def invalidate_config_cache() -> None:
            try:
                cache.delete(f"{TENANT_CONFIG_CACHE_PREFIX}{tenant.id}")
            except Exception:
                logger.exception(
                    "Could not invalidate tenant configuration cache for %s", tenant.id
                )

        transaction.on_commit(invalidate_config_cache)
    return capabilities


RESERVED_SUBDOMAINS: set[str] = {
    "www",
    "api",
    "admin",
    "app",
    "platform",
    "mail",
    "support",
    "static",
    "cdn",
    "auth",
    "billing",
    "dev",
    "staging",
    "status",
    "portal",
}

SLUG_PATTERN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")

FEATURE_LABEL_TO_CAPABILITY: dict[str, str] = {
    "bookings": TenantCapability.LODGING.value,
    "lodging": TenantCapability.LODGING.value,
    "rooms": TenantCapability.LODGING.value,
    "dining": TenantCapability.DINING.value,
    "menu": TenantCapability.DINING.value,
    "menu & ordering": TenantCapability.DINING.value,
    "experiences": TenantCapability.EXPERIENCES.value,
    "spa & rituals": TenantCapability.EXPERIENCES.value,
    "loyalty": TenantCapability.LOYALTY.value,
    "crm": TenantCapability.CRM.value,
    "ai concierge": TenantCapability.AI_CONCIERGE.value,
    "aiconcierge": TenantCapability.AI_CONCIERGE.value,
    "favorites": TenantCapability.FAVORITES.value,
    "table reservations": TenantCapability.TABLE_RESERVATIONS.value,
    "tablereservations": TenantCapability.TABLE_RESERVATIONS.value,
    "qr table ordering": TenantCapability.QR_TABLE_ORDERING.value,
    "qrtableordering": TenantCapability.QR_TABLE_ORDERING.value,
    "pos quick billing": TenantCapability.POS_QUICK_BILLING.value,
    "posquickbilling": TenantCapability.POS_QUICK_BILLING.value,
    "happy hour offers": TenantCapability.HAPPY_HOUR_OFFERS.value,
    "happyhouroffers": TenantCapability.HAPPY_HOUR_OFFERS.value,
    "split bill": TenantCapability.SPLIT_BILL.value,
    "splitbill": TenantCapability.SPLIT_BILL.value,
    "printer routing": TenantCapability.PRINTER_ROUTING.value,
    "printerrouting": TenantCapability.PRINTER_ROUTING.value,
}

DINING_ONLY_PROPERTY_TYPES: set[str] = {
    "dining",
    "dining_only",
    "restaurant",
    "restaurant & bar",
    "cafe / bistro",
    "fine dining",
}

# State Transition Matrix
TENANT_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"provisioning", "cancelled"},
    "provisioning": {"onboarding", "active", "cancelled"},
    "onboarding": {"active", "cancelled"},
    "active": {"suspended", "past_due", "cancelled"},
    "past_due": {"active", "suspended", "cancelled"},
    "suspended": {"active", "cancelled"},
    "cancelled": set(),  # terminal state
}


def normalize_tenant_slug(raw_subdomain: str | None, fallback_name: str) -> str:
    """Derives and validates a canonical DNS-safe tenant slug (auto-generating if omitted)."""
    candidate = (raw_subdomain or "").strip().lower()
    explicit = bool(candidate)
    if candidate:
        # Strip scheme if caller passed a full URL
        candidate = re.sub(r"^https?://", "", candidate)
        candidate = candidate.split("/")[0].split(":")[0]
        # Strip known base domains
        base_domain = str(getattr(settings, "TENANT_BASE_DOMAIN", "getstarehe.com")).lower()
        dev_base_domain = str(getattr(settings, "TENANT_DEV_BASE_DOMAIN", "localhost")).lower()
        for suffix in (f".{base_domain}", f".{dev_base_domain}"):
            if candidate.endswith(suffix):
                candidate = candidate[: -len(suffix)]
        candidate = candidate.split(".")[0]
    else:
        base_slug = slugify(fallback_name)[:54].strip("-")
        if len(base_slug) < 3 or base_slug in RESERVED_SUBDOMAINS:
            base_slug = f"tenant-{secrets.token_hex(4)}"
        candidate = base_slug
        if Tenant.objects.filter(slug=candidate).exists():
            candidate = f"{base_slug}-{secrets.token_hex(3)}"

    if explicit and (
        len(candidate) < 3 or len(candidate) > 63 or not SLUG_PATTERN.match(candidate)
    ):
        raise ValidationError(
            "Subdomain/slug must be 3-63 characters using lowercase letters, numbers, "
            "and hyphens (no leading or trailing hyphen)."
        )
    if candidate in RESERVED_SUBDOMAINS:
        raise ValidationError(f"Subdomain '{candidate}' is a reserved system keyword.")

    return candidate


def _normalize_capabilities_and_fulfillment(
    business_type: str,
    requested_features: list[str] | None,
    requested_fulfillment: dict[str, bool] | None,
) -> tuple[list[str], dict[str, bool]]:
    valid_caps = set(TenantCapability.values())
    if business_type == "dining_only":
        default_caps = [
            TenantCapability.DINING.value,
            TenantCapability.FAVORITES.value,
            TenantCapability.TABLE_RESERVATIONS.value,
            TenantCapability.QR_TABLE_ORDERING.value,
        ]
        default_fulfillment = {
            "dineIn": True,
            "roomService": False,
            "takeaway": True,
            "delivery": False,
        }
    else:
        default_caps = [
            TenantCapability.LODGING.value,
            TenantCapability.DINING.value,
            TenantCapability.LOYALTY.value,
            TenantCapability.FAVORITES.value,
            TenantCapability.TABLE_RESERVATIONS.value,
            TenantCapability.QR_TABLE_ORDERING.value,
            TenantCapability.EXPERIENCES.value,
        ]
        default_fulfillment = {
            "dineIn": True,
            "roomService": True,
            "takeaway": False,
            "delivery": False,
        }

    fulfillment = dict(default_fulfillment)
    if requested_fulfillment:
        for k in ("dineIn", "roomService", "takeaway", "delivery"):
            if k in requested_fulfillment:
                fulfillment[k] = bool(requested_fulfillment[k])

    if requested_features:
        mapped: list[str] = []
        for raw_feat in requested_features:
            cleaned = str(raw_feat).strip()
            cap = (
                cleaned
                if cleaned in valid_caps
                else FEATURE_LABEL_TO_CAPABILITY.get(cleaned.lower())
            )
            if cap and cap not in mapped:
                mapped.append(cap)
        capabilities = mapped or list(default_caps)
    else:
        capabilities = list(default_caps)

    # Enforce canonical invariants so provisioning succeeds cleanly
    if business_type == "dining_only":
        capabilities = [c for c in capabilities if c != TenantCapability.LODGING.value]
        if TenantCapability.DINING.value not in capabilities:
            capabilities.insert(0, TenantCapability.DINING.value)
        fulfillment["roomService"] = False
        if not (fulfillment["dineIn"] or fulfillment["takeaway"] or fulfillment["delivery"]):
            fulfillment["dineIn"] = True
    else:
        if fulfillment["roomService"] and (
            TenantCapability.LODGING.value not in capabilities
            or TenantCapability.DINING.value not in capabilities
        ):
            fulfillment["roomService"] = False

    if (
        TenantCapability.QR_TABLE_ORDERING.value in capabilities
        or TenantCapability.TABLE_RESERVATIONS.value in capabilities
    ) and not fulfillment["dineIn"]:
        fulfillment["dineIn"] = True

    return capabilities, fulfillment


def create_tenant(
    *,
    name: str,
    subdomain: str | None = None,
    business_type: str | None = None,
    property_type: str | None = None,
    is_dining_only: bool | None = None,
    country: str = "KE",
    rooms_count: int = 0,
    plan_slug: str | None = None,
    features: list[str] | None = None,
    fulfillment: dict[str, bool] | None = None,
    owner_email: str | None = None,
    branding: dict[str, Any] | None = None,
    contact: dict[str, Any] | None = None,
    tenant_status: str = "active",
    user_id: str | None = None,
) -> tuple[Tenant, str]:
    """
    Provisions a new tenant organization in the database (PLT-TEN-006):
    - Creates Tenant, Domain records (including `<slug>.localhost` in dev), TenantConfig,
      and optional Plan Subscription inside a single atomic transaction.
    - Emits an immutable AuditEvent and transactional OutboxMessage.
    """
    clean_name = name.strip()
    if not clean_name:
        raise ValidationError("Tenant name is required.")

    if Tenant.objects.filter(name__iexact=clean_name).exists():
        raise ConflictError(f"A tenant with the name '{clean_name}' already exists.")

    slug = normalize_tenant_slug(subdomain, clean_name)

    # Normalize business_type from explicit business_type, is_dining_only, or property_type label
    if business_type in ("hotel", "dining_only"):
        resolved_business_type = business_type
    elif is_dining_only is True:
        resolved_business_type = "dining_only"
    elif (property_type or "").strip().lower() in DINING_ONLY_PROPERTY_TYPES:
        resolved_business_type = "dining_only"
    elif (business_type or "").strip().lower() in DINING_ONLY_PROPERTY_TYPES:
        resolved_business_type = "dining_only"
    else:
        resolved_business_type = "hotel"

    base_domain = str(getattr(settings, "TENANT_BASE_DOMAIN", "getstarehe.com")).strip().lower()
    dev_enabled = bool(getattr(settings, "TENANT_DEV_DOMAIN_ENABLED", False))
    dev_base_domain = str(getattr(settings, "TENANT_DEV_BASE_DOMAIN", "localhost")).strip().lower()

    prod_host = f"{slug}.{base_domain}"
    dev_host = f"{slug}.{dev_base_domain}"

    if (
        Tenant.objects.filter(slug=slug).exists()
        or Domain.objects.filter(host__in=[prod_host, dev_host]).exists()
    ):
        raise ConflictError(f"Tenant slug or domain '{slug}' is already in use.")

    capabilities, resolved_fulfillment = _normalize_capabilities_and_fulfillment(
        resolved_business_type,
        features,
        fulfillment,
    )

    resolved_branding: dict[str, Any] = {
        "logoUrl": "",
        "faviconUrl": "",
        "heroTitle": clean_name,
        "heroSubtitle": "Hospitality Elevated",
        "primaryColor": "#1b4d3e",
        "accentColor": "#c5a059",
    }
    if branding:
        resolved_branding.update(branding)

    resolved_contact: dict[str, Any] = {
        "email": owner_email or f"info@{slug}.com",
        "phone": "",
        "address": f"{country}",
    }
    if contact:
        resolved_contact.update(contact)

    config_payload: dict[str, Any] = {
        "capabilities": capabilities,
        "fulfillment": resolved_fulfillment,
        "branding": resolved_branding,
        "contact": resolved_contact,
        "country": country,
        "roomsCount": 0 if resolved_business_type == "dining_only" else max(0, int(rooms_count)),
    }
    if property_type:
        config_payload["propertyType"] = property_type
    if owner_email:
        config_payload["ownerEmail"] = owner_email

    try:
        with transaction.atomic():
            tenant = Tenant.objects.create(
                slug=slug,
                name=clean_name,
                business_type=resolved_business_type,
                status=tenant_status,
            )

            # Create canonical platform subdomain and, in development, <slug>.localhost
            if dev_enabled:
                Domain.objects.create(
                    tenant=tenant,
                    host=dev_host,
                    kind="platform_subdomain",
                    is_verified=True,
                    is_primary=True,
                )
                Domain.objects.create(
                    tenant=tenant,
                    host=prod_host,
                    kind="platform_subdomain",
                    is_verified=True,
                    is_primary=False,
                )
            else:
                Domain.objects.create(
                    tenant=tenant,
                    host=prod_host,
                    kind="platform_subdomain",
                    is_verified=True,
                    is_primary=True,
                )

            TenantConfig.objects.create(tenant=tenant, config=config_payload)

            # Attach subscription if matching plan exists
            plan: Plan | None = None
            if plan_slug:
                plan_key = plan_slug.strip().lower()
                plan = (
                    Plan.objects.filter(slug__iexact=plan_key).first()
                    or Plan.objects.filter(name__iexact=plan_slug.strip()).first()
                )
            if plan is None:
                plan = Plan.objects.filter(slug="starter").first() or Plan.objects.first()

            if plan is not None:
                Subscription.objects.create(tenant=tenant, plan=plan, status="active")

            audit_event = record_audit_event(
                action="tenant.created",
                resource_type="Tenant",
                resource_id=str(tenant.id),
                changes={
                    "slug": slug,
                    "name": clean_name,
                    "business_type": resolved_business_type,
                    "status": tenant_status,
                    "domains": [dev_host, prod_host] if dev_enabled else [prod_host],
                },
                tenant_id=str(tenant.id),
                user_id=user_id,
                audience="platform",
            )

            enqueue_outbox_message(
                event_type="tenant.created",
                payload={
                    "tenant_id": str(tenant.id),
                    "slug": slug,
                    "name": clean_name,
                    "business_type": resolved_business_type,
                    "status": tenant_status,
                },
                tenant_id=str(tenant.id),
            )

            return tenant, str(audit_event.id)
    except IntegrityError as exc:
        raise ConflictError(f"Tenant slug or domain '{slug}' is already in use.") from exc


def update_tenant_status(
    tenant_id: str,
    new_status: str,
    reason: str,
    user_id: str | None = None,
) -> tuple[Tenant, str]:
    """
    Super-admin suspension, reactivation, or cancellation of a tenant (PLT-TEN-003):
    - Validates allowed state transitions (invalid transition -> 422).
    - Requires mandatory reason (min 5 characters).
    - Increments tenant version.
    - Invalidates domain cache, config cache, and theme cache in Redis.
    - Emits an append-only AuditEvent.
    - Dispatches a transactional OutboxMessage with CDN purge key.
    """
    if not reason or len(reason.strip()) < 5:
        raise ValidationError("Audit reason is required and must be at least 5 characters.")

    with transaction.atomic():
        tenant = Tenant.objects.filter(id=tenant_id).first()
        if not tenant:
            raise NotFoundError(f"Tenant with id '{tenant_id}' not found.")

        old_status = tenant.status

        # Validate transition matrix (must not be same state, and must be in allowed transitions)
        allowed_targets = TENANT_STATUS_TRANSITIONS.get(old_status, set())
        if new_status == old_status or new_status not in allowed_targets:
            raise InvalidStateTransitionError(
                detail=(
                    f"Invalid status transition from '{old_status}' to '{new_status}'. "
                    f"Permitted next states for '{old_status}': "
                    f"{sorted(allowed_targets) or 'None (terminal)'}."
                )
            )

        tenant.status = new_status
        tenant.version += 1
        tenant.save(update_fields=["status", "version", "updated_at"])

        # 1. Invalidate Redis domain and config caches
        for domain in tenant.domains.all():
            cache_key = f"{DOMAIN_CACHE_PREFIX}{domain.host.lower()}"
            try:
                cache.delete(cache_key)
            except Exception as exc:
                logger.debug("Failed deleting domain cache %s: %s", cache_key, exc)

        try:
            cache.delete(f"{TENANT_CONFIG_CACHE_PREFIX}{tenant.id}")
            cache.delete(f"{TENANT_THEME_CACHE_PREFIX}{tenant.id}")
        except Exception as exc:
            logger.debug("Failed deleting config cache: %s", exc)

        # 2. Record immutable audit event
        audit_event = record_audit_event(
            action="tenant.status_changed",
            resource_type="Tenant",
            resource_id=str(tenant.id),
            changes={
                "status": [old_status, new_status],
                "reason": reason,
                "version": tenant.version,
            },
            tenant_id=str(tenant.id),
            user_id=user_id,
            audience="platform",
        )

        # 3. Write transactional outbox message with CDN purge key
        enqueue_outbox_message(
            event_type="tenant.status_changed",
            payload={
                "tenant_id": str(tenant.id),
                "old_status": old_status,
                "new_status": new_status,
                "reason": reason,
                "version": tenant.version,
                "cdn_purge_key": f"tenant-{tenant.id}",
            },
            tenant_id=str(tenant.id),
        )

        return tenant, str(audit_event.id)
