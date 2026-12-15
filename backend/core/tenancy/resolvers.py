"""Domain and tenant-identifier resolver registries for dependency inversion."""

from collections.abc import Callable

DomainResolver = Callable[[str], tuple[str, str] | None]
TenantIdentifierResolver = Callable[[str], tuple[str, str] | None]

_domain_resolver: DomainResolver | None = None
_tenant_identifier_resolver: TenantIdentifierResolver | None = None


def set_domain_resolver(resolver: DomainResolver) -> None:
    """Registers the domain resolution function (called during tenants app initialization)."""
    global _domain_resolver
    _domain_resolver = resolver


def get_domain_resolver() -> DomainResolver | None:
    """Retrieves the registered domain resolution function."""
    return _domain_resolver


def set_tenant_identifier_resolver(resolver: TenantIdentifierResolver) -> None:
    """Registers tenant resolution by UUID or slug (for /t/<tenantId> path routing)."""
    global _tenant_identifier_resolver
    _tenant_identifier_resolver = resolver


def get_tenant_identifier_resolver() -> TenantIdentifierResolver | None:
    """Retrieves the registered tenant UUID/slug resolution function."""
    return _tenant_identifier_resolver
