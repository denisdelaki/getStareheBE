"""Tenants domain services managing tenant provisioning, config, and status transitions."""

import logging

from django.core.cache import cache
from django.db import transaction

from core.audit.services import record_audit_event
from core.errors.catalog import (
    InvalidStateTransitionError,
    NotFoundError,
    ValidationError,
)
from core.outbox.services import enqueue_outbox_message
from tenants.models import Tenant

logger = logging.getLogger("starehe.tenants")

DOMAIN_CACHE_PREFIX = "starehe:domain:"
TENANT_CONFIG_CACHE_PREFIX = "starehe:tenant_config:"
TENANT_THEME_CACHE_PREFIX = "starehe:tenant_theme:"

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
