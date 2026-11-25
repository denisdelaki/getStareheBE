"""Abstract base model for all tenant-owned entities in getStarehe."""

import uuid
from typing import Any

from django.db import models

from core.tenancy.context import get_active_tenant_id
from core.tenancy.managers import TenantScopedManager, UnscopedManager


class TenantOwnedModel(models.Model):
    """
    Abstract base class providing:
    - Non-nullable tenant_id column
    - Optimistic concurrency version column
    - Audit timestamps (created_at, updated_at)
    - Automatic TenantScopedManager as default 'objects'
    - Explicit 'all_tenants' UnscopedManager for platform auditing
    - Save-time tenant binding and immutability invariants
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField(null=False, db_index=True, editable=False)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects: TenantScopedManager[Any] = TenantScopedManager()
    all_tenants: UnscopedManager[Any] = UnscopedManager()
    unscoped: UnscopedManager[Any] = UnscopedManager()

    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=["tenant_id", "id"]),
            models.Index(fields=["tenant_id", "created_at"]),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Enforce tenant assignment
        if not self.tenant_id:
            active_tenant = get_active_tenant_id()
            if not active_tenant:
                raise ValueError(
                    f"Cannot save {self.__class__.__name__}: active tenant context is required."
                )
            self.tenant_id = uuid.UUID(str(active_tenant))

        # Enforce tenant immutability on existing instances
        if self.pk and not self._state.adding:
            original = self.__class__.all_tenants.filter(pk=self.pk).values("tenant_id").first()
            if original and str(original["tenant_id"]) != str(self.tenant_id):
                raise ValueError(
                    f"tenant_id is immutable and cannot be changed on {self.__class__.__name__}."
                )

        super().save(*args, **kwargs)
