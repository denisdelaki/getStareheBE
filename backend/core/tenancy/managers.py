"""Tenant-scoped querysets and managers enforcing Layer 2 multi-tenant defense."""

from typing import TYPE_CHECKING, TypeVar

from django.db import models

from core.tenancy.context import get_active_tenant_id

if TYPE_CHECKING:
    from core.tenancy.models import TenantOwnedModel

_T = TypeVar("_T", bound="TenantOwnedModel")


class TenantScopedQuerySet(models.QuerySet[_T]):
    """QuerySet that automatically scopes all queries to the active tenant."""

    def filter_by_tenant(self, tenant_id: str | None = None) -> "TenantScopedQuerySet[_T]":
        active_id = tenant_id or get_active_tenant_id()
        if not active_id:
            # Default deny: no active tenant returns empty queryset
            return self.none()
        return self.filter(tenant_id=active_id)


class TenantScopedManager(models.Manager[_T]):
    """Default model manager enforcing tenant scoping on every queryset."""

    def get_queryset(self) -> TenantScopedQuerySet[_T]:
        tenant_id = get_active_tenant_id()
        qs: TenantScopedQuerySet[_T] = TenantScopedQuerySet(self.model, using=self._db)
        if not tenant_id:
            # Default deny: query without tenant context yields zero rows
            return qs.none()
        return qs.filter(tenant_id=tenant_id)


class UnscopedManager(models.Manager[_T]):
    """
    Explicit unscoped manager for platform-wide operations and system background jobs.
    Greppable as 'all_tenants' across the codebase for auditability.
    """

    def get_queryset(self) -> models.QuerySet[_T]:
        return super().get_queryset()
