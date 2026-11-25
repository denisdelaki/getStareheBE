"""Audit recording services with automatic context extraction."""

import uuid
from typing import Any

from core.audit.models import AuditEvent
from core.tenancy.context import (
    get_active_tenant_id,
    get_active_trace_id,
    get_active_user_context,
)


def record_audit_event(
    action: str,
    resource_type: str,
    resource_id: str,
    changes: dict[str, Any] | None = None,
    tenant_id: str | None = None,
    user_id: str | None = None,
    audience: str | None = None,
    ip_address: str | None = None,
    trace_id: str | None = None,
) -> AuditEvent:
    """
    Creates an immutable audit record within the current database transaction.
    Extracts missing tenancy and actor attributes from ambient execution contexts.
    """
    if not tenant_id:
        active_t = get_active_tenant_id()
        tenant_id = str(active_t) if active_t else None

    if not trace_id:
        trace_id = get_active_trace_id() or ""

    user_ctx = get_active_user_context()
    if user_ctx:
        if not user_id and user_ctx.get("user_id"):
            user_id = str(user_ctx["user_id"])
        if not audience and user_ctx.get("audience"):
            audience = str(user_ctx["audience"])

    tenant_uuid = uuid.UUID(tenant_id) if tenant_id else None
    user_uuid = uuid.UUID(user_id) if user_id else None

    return AuditEvent.objects.create(
        tenant_id=tenant_uuid,
        user_id=user_uuid,
        audience=audience or "",
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        changes=changes or {},
        ip_address=ip_address,
        trace_id=trace_id,
    )
