# Files Domain App

## Scope & Boundary
Files domain: Signed S3-compatible upload generation, asset verification, tenant media isolation.

## Architectural Contract
- **Models**: Tenant-owned models inherit from `core.tenancy.models.TenantOwnedModel`.
- **Mutations**: External callers must call functions in `services.py`. No business logic in serializers or views.
- **Queries**: External callers must query via `selectors.py`.
- **Cross-Domain Imports**: Cross-domain calls must only invoke public services or selectors, never internal models or private helpers.
