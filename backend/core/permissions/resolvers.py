"""Dependency-inversion hooks for tenant capability and user permission resolution."""

import logging
from collections.abc import Callable

logger = logging.getLogger("starehe.permissions")

# Signature: (tenant_id: str, capability_name: str) -> bool
CapabilityResolver = Callable[[str, str], bool]
_capability_resolver: CapabilityResolver | None = None


def register_capability_resolver(resolver: CapabilityResolver) -> None:
    """Registers domain callback to query tenant capabilities without core importing tenants."""
    global _capability_resolver
    _capability_resolver = resolver


def check_tenant_capability(tenant_id: str, capability_name: str) -> bool:
    """Checks whether the given tenant has the capability enabled."""
    if _capability_resolver is None:
        # Default allow if resolver not registered yet (e.g. during isolated tests)
        return True
    return _capability_resolver(tenant_id, capability_name)
