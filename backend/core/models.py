"""Core app models re-exported for Django discovery."""

from core.audit.models import AuditEvent
from core.outbox.models import OutboxMessage

__all__ = ["AuditEvent", "OutboxMessage"]
