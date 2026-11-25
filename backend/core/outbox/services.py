"""Transactional outbox producer and dispatcher registration."""

import logging
import uuid
from collections.abc import Callable
from typing import Any

from core.outbox.models import OutboxMessage
from core.tenancy.context import get_active_tenant_id

logger = logging.getLogger("starehe.outbox")

# Signature: (event_type: str, payload: dict[str, Any], tenant_id: str | None) -> None
EventHandler = Callable[[str, dict[str, Any], str | None], None]
_event_handlers: dict[str, list[EventHandler]] = {}


def register_event_handler(event_type: str, handler: EventHandler) -> None:
    """Registers domain handler for outbox events."""
    handlers = _event_handlers.setdefault(event_type, [])
    if handler not in handlers:
        handlers.append(handler)


def get_handlers_for_event(event_type: str) -> list[EventHandler]:
    """Returns all registered handlers for an event type, including wildcard '*' handlers."""
    handlers = list(_event_handlers.get(event_type, []))
    wildcards = _event_handlers.get("*", [])
    for w in wildcards:
        if w not in handlers:
            handlers.append(w)
    return handlers


def enqueue_outbox_message(
    event_type: str,
    payload: dict[str, Any],
    tenant_id: str | None = None,
) -> OutboxMessage:
    """
    Enqueues an outbox message within the active database transaction.
    Extracts tenant_id from active tenant context if not supplied.
    """
    if not tenant_id:
        active_t = get_active_tenant_id()
        tenant_id = str(active_t) if active_t else None

    tenant_uuid = uuid.UUID(tenant_id) if tenant_id else None

    return OutboxMessage.objects.create(
        tenant_id=tenant_uuid,
        event_type=event_type,
        payload=payload,
        status="pending",
    )
