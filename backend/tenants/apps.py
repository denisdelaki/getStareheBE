from django.apps import AppConfig


class TenantsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "tenants"

    def ready(self) -> None:
        import tenants.signals  # noqa: F401
        from core.csrf.validators import set_tenant_origin_validator
        from core.permissions.resolvers import register_capability_resolver
        from core.tenancy.resolvers import set_domain_resolver, set_tenant_identifier_resolver
        from tenants.selectors import (
            has_tenant_capability,
            is_valid_tenant_domain,
            resolve_tenant_from_domain,
            resolve_tenant_from_identifier,
        )

        set_domain_resolver(resolve_tenant_from_domain)
        set_tenant_identifier_resolver(resolve_tenant_from_identifier)
        set_tenant_origin_validator(is_valid_tenant_domain)
        register_capability_resolver(has_tenant_capability)
