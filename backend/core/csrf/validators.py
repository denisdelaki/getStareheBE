"""Origin validation registry enabling dependency inversion for dynamic tenant CSRF."""

from collections.abc import Callable

TenantOriginValidator = Callable[[str, str | None], bool]

_origin_validator: TenantOriginValidator | None = None


def set_tenant_origin_validator(validator: TenantOriginValidator) -> None:
    """Registers tenant origin validator callback (called during tenants app initialization)."""
    global _origin_validator
    _origin_validator = validator


def get_tenant_origin_validator() -> TenantOriginValidator | None:
    """Retrieves registered tenant origin validator."""
    return _origin_validator
