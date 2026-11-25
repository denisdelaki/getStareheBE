"""Domain resolver registry enabling dependency inversion for tenant resolution."""

from collections.abc import Callable

DomainResolver = Callable[[str], tuple[str, str] | None]

_domain_resolver: DomainResolver | None = None


def set_domain_resolver(resolver: DomainResolver) -> None:
    """Registers the domain resolution function (called during tenants app initialization)."""
    global _domain_resolver
    _domain_resolver = resolver


def get_domain_resolver() -> DomainResolver | None:
    """Retrieves the registered domain resolution function."""
    return _domain_resolver
