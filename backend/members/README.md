# Members Domain App

## Scope & Boundary
Members domain: Guest profiles, loyalty points ledger & tiers, rewards redemption, favorites, saved cards.

## Architectural Contract
- **Models**: Tenant-owned models inherit from `core.tenancy.models.TenantOwnedModel`.
- **Mutations**: External callers must call functions in `services.py`. No business logic in serializers or views.
- **Queries**: External callers must query via `selectors.py`.
- **Cross-Domain Imports**: Cross-domain calls must only invoke public services or selectors, never internal models or private helpers.
