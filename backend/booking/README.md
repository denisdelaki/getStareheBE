# Booking Domain App

## Scope & Boundary
Booking domain: Stay reservation holds, quotes, availability search, check-in, calendar ICS generation.

## Architectural Contract
- **Models**: Tenant-owned models inherit from `core.tenancy.models.TenantOwnedModel`.
- **Mutations**: External callers must call functions in `services.py`. No business logic in serializers or views.
- **Queries**: External callers must query via `selectors.py`.
- **Cross-Domain Imports**: Cross-domain calls must only invoke public services or selectors, never internal models or private helpers.
