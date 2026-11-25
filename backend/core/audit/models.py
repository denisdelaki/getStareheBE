"""Append-only audit trail capturing security mutations and tenant configuration changes."""

import uuid
from typing import Any

from django.db import models


class AuditEvent(models.Model):
    """
    Append-only audit event record:
    - Immutable: Updates and deletions are rejected at the ORM layer.
    - Captures actor identity, audience, tenant context, resource changes, and trace ID.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField(null=True, blank=True, db_index=True)
    user_id = models.UUIDField(null=True, blank=True, db_index=True)
    audience = models.CharField(max_length=20, blank=True, db_index=True)
    action = models.CharField(max_length=100, db_index=True)
    resource_type = models.CharField(max_length=100, db_index=True)
    resource_id = models.CharField(max_length=100, db_index=True)
    changes = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    trace_id = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "core_audit_events"
        indexes = [
            models.Index(fields=["tenant_id", "created_at"]),
            models.Index(fields=["resource_type", "resource_id"]),
            models.Index(fields=["user_id", "action"]),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        actor = self.user_id or "system"
        target = f"{self.resource_type}:{self.resource_id}"
        return f"[{self.created_at}] {self.action} on {target} by {actor}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Enforces append-only immutability: existing records cannot be modified."""
        if not self._state.adding:
            raise ValueError("AuditEvent records are append-only and cannot be modified.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        """Enforces append-only immutability: records cannot be deleted."""
        raise PermissionError("AuditEvent records are append-only and cannot be deleted.")
