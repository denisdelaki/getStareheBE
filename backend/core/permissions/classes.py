"""Audience, capability, and role-based DRF permission classes."""

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from core.errors.catalog import CapabilityDisabledError
from core.permissions.resolvers import check_tenant_capability
from core.tenancy.context import get_active_tenant_id


def HasCapability(required_capability: str) -> type[BasePermission]:
    """
    Permission factory enforcing that the active tenant has the required capability enabled:
    - If capability is absent, immediately aborts with 403 CAPABILITY_DISABLED.
    """

    class _HasCapabilityPermission(BasePermission):
        def has_permission(self, request: Request, view: APIView) -> bool:
            tenant_id = get_active_tenant_id() or getattr(
                getattr(request, "_request", request), "tenant_id", None
            )
            if not tenant_id:
                # If no tenant context exists (e.g. platform admin), skip or allow
                return True

            enabled = check_tenant_capability(str(tenant_id), str(required_capability))
            if not enabled:
                raise CapabilityDisabledError(
                    detail=f"Capability '{required_capability}' is disabled for this property."
                )
            return True

    return _HasCapabilityPermission


def IsAudience(*allowed_audiences: str) -> type[BasePermission]:
    """Permission factory restricting endpoint access to specific user audiences."""

    class _IsAudiencePermission(BasePermission):
        def has_permission(self, request: Request, view: Any) -> bool:
            user = request.user
            if not user or not user.is_authenticated:
                return False
            audience = getattr(user, "audience", None)
            return audience in allowed_audiences

    return _IsAudiencePermission


def HasPermission(required_permission: str) -> type[BasePermission]:
    """Permission factory enforcing fine-grained staff administrative privileges."""

    class _HasPermission(BasePermission):
        def has_permission(self, request: Request, view: Any) -> bool:
            user = request.user
            if not user or not user.is_authenticated:
                return False
            user_perms: set[str] = getattr(user, "permissions", set()) or set()
            return str(required_permission) in user_perms

    return _HasPermission
