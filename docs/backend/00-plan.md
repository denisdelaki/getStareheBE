# Phase 0 Architecture & Execution Plan: getStarehe Backend

**System**: `getStarehe` Hospitality SaaS Backend (Modular Monolith)  
**Author**: Senior Django/PostgreSQL Engineer  
**Status**: Pending User Confirmation (Phase 0 Review Gate)  
**Target Root**: `/Users/kipyegondenis/Documents/personalProjects/getStareheBE`

---

## 1. Confirmed Architectural Decisions (D1–D6)

### D1. Runtime, Framework, Package Management & Tooling
* **Framework**: **Django 5.2 LTS** (Latest LTS release, supported through April 2028; Python 3.12 target runtime, fully compatible with 3.10–3.13) + **Django REST Framework (DRF) 3.15+**.
* **Database & Caching**: **PostgreSQL 16+** with Row-Level Security (RLS) + **Redis 7+** (cache, session revocation blacklist, rate-limiting, and Celery broker).
* **Asynchronous Jobs**: **Celery 5.4+** with **Celery Beat** for outbox publishing, session cleanup, and async tasks.
* **Package Management**: **`uv` (Proposed)**.
  * *Rationale*: `uv` provides 10–100× faster dependency resolution and virtualenv installation compared to Poetry, uses standard `pyproject.toml` (PEP 517/518/621), generates deterministic `uv.lock`, and significantly reduces Docker build and CI times.
* **Code Quality & Testing**:
  * **Ruff** for formatting and linting (replacing Black, Flake8, and isort).
  * **mypy** in strict mode on `core/` with `django-stubs` and `djangorestframework-stubs`.
  * **pytest** + `pytest-django`, `pytest-xdist`, `factory_boy`, `Hypothesis` for property-based testing, and `django-assert-num-queries` for N+1 query prevention.

### D2. Multi-Tenancy Architecture (Shared Schema + Defense in Depth)
* **Storage Model**: **ONE shared database schema**. Every tenant-owned table carries a non-nullable `tenant_id: UUID` column.
* **No `django-tenants`**: Strict rejection of schema-per-tenant or database-per-tenant complexity.
* **Three-Layer Defense in Depth**:
  1. **Layer 1 (Request Context)**: Tenant resolved early in request lifecycle and bound to Python `ContextVar` (`core.tenancy.context`).
  2. **Layer 2 (ORM Scoping)**: `TenantOwnedModel` abstract base class with `TenantScopedManager` auto-filtering all querysets (`WHERE tenant_id = :active_tenant_id`). Model `save()` forbids missing or mutated `tenant_id`. An `unscoped` manager exists exclusively for audited platform-wide operations and is grep-able (`all_tenants`).
  3. **Layer 3 (PostgreSQL Row-Level Security)**: `ENABLE ROW LEVEL SECURITY` + `FORCE ROW LEVEL SECURITY` on all tenant-owned tables.
     * Policy: `USING (tenant_id = current_setting('app.tenant_id', true)::uuid) WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid)`.
     * `ATOMIC_REQUESTS = True`. At the beginning of each request transaction, execute `SELECT set_config('app.tenant_id', %s, true)` (transaction-local parameter, safe under PgBouncer transaction pooling).
     * `DISABLE_SERVER_SIDE_CURSORS = True` configured for PgBouncer compatibility.
     * Application connects as a non-superuser, non-owner role (`starehe_app`) without `BYPASSRLS`. Database migrations run as `starehe_owner`.
     * Test harness bootstraps a non-owner database role to prove RLS enforcement cannot be silently bypassed in tests.

### D3. Session & Authentication Model
* **Opaque Server-Side Sessions**: Zero JWTs stored in client storage or cookies.
* **Storage**: Custom `Session` database model storing a SHA-256 hash of a cryptographically random 256-bit token, user foreign key, tenant foreign key, audience, device/IP fingerprints, idle expiry, and absolute expiry.
* **Audience-Specific Host-Only Cookies**:
  * **Member Portal**: `__Host-mbr_sid` (`Secure; HttpOnly; Path=/; SameSite=Lax; NO Domain attribute`)
  * **Admin Dashboard**: `__Host-adm_sid` (`Secure; HttpOnly; Path=/; SameSite=Lax; NO Domain attribute`)
  * **Platform Admin**: `__Host-plt_sid` (`Secure; HttpOnly; Path=/; SameSite=Strict; NO Domain attribute`)
* **Session Lifecycle**:
  * Sliding idle timeout (default 15 minutes) + absolute maximum timeout (default 24 hours).
  * Inventory refresh endpoints (`/auth/*/refresh`) converted to **Session Extension** endpoints that validate sliding expiration and extend `idle_expires_at`.
* **CSRF Protection**:
  * Double-submit cookie pattern: Client-readable cookie `XSRF-TOKEN` (`HttpOnly=False; Secure; Path=/; SameSite=Lax`) paired with required request header `X-XSRF-TOKEN`.
  * `CSRF_COOKIE_NAME = "XSRF-TOKEN"`, `CSRF_HEADER_NAME = "HTTP_X_XSRF_TOKEN"`, `CSRF_COOKIE_HTTPONLY = False`.
  * Custom dynamic Origin/Referer verification middleware checking the request against the active tenant's verified domains (since Django's `CSRF_TRUSTED_ORIGINS` is static).

### D4. API Contract & OpenAPI 3.1 Gap Analysis
* **Framework**: DRF with **`drf-spectacular`**.
* **OpenAPI 3.1 Status & Fix**:
  * *Reported Gap*: `drf-spectacular` defaults to OpenAPI `3.0.3` for backwards compatibility with legacy UI renderers.
  * *Resolution*: `drf-spectacular` natively supports OpenAPI 3.1.0 via `SPECTACULAR_SETTINGS = {'OAS_VERSION': '3.1.0', ...}`. We will enable this explicitly.
  * *CI Drift Enforcement*: A dedicated CI check (`make schema-diff`) will export `schema.yaml` via `manage.py spectacular` and diff against the approved OpenAPI specifications, failing the build on unapproved contract drift.

### D5. Payments Data Model Strategy (Per-Tenant vs Platform Payouts)
* **Dual-Architecture Schema**:
  To support both per-tenant direct credentials (e.g., individual M-Pesa Till/Paybill numbers and custom Stripe keys) and platform-collected aggregator payouts without refactoring, the schema will implement:
  * `PaymentGatewayAccount`: Tenant-owned model storing gateway provider (`mpesa`, `stripe`, `paypal`), mode (`direct` vs `platform_managed`), status, and an encrypted envelope payload containing credentials (API key, consumer secret, passkey).
  * `PaymentTransaction`: Tenant-owned ledger record tracking gross amount, fee/commission deductions, net amount, currency, gateway reference, and payout status.
  * *Decision requested from user*: See Section 3 for the explicit choice to confirm.

### D6. Hosting & Containerization Strategy
* **Local & CI Stack (`docker-compose.yml`)**:
  * `web`: Django ASGI application (Gunicorn + Uvicorn workers).
  * `realtime`: Dedicated lightweight ASGI worker for Server-Sent Events (SSE) order tracking.
  * `worker`: Celery worker process.
  * `beat`: Celery Beat scheduler.
  * `postgres`: PostgreSQL 16 with custom role initialization script.
  * `pgbouncer`: PgBouncer configured in `pool_mode = transaction`.
  * `redis`: Redis 7 alpine.
  * `minio`: S3-compatible local object store with pre-provisioned `getstarehe-assets` bucket.
  * `mailpit`: Local SMTP server with Web UI on port 8025.
* **Production-Neutral Operations**: Documented in `docs/backend/README.md` detailing CPU/memory limits, connection pools, and environment variable contracts.

---

## 2. Project Layout & Architecture

The modular monolith is organized under `backend/` with clear architectural layers and strict import boundaries enforced by `import-linter`:

```text
backend/
├── pyproject.toml
├── uv.lock
├── Makefile
├── docker-compose.yml
├── Dockerfile
├── .importlinter
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── celery.py
│   ├── urls.py
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── dev.py
│       ├── test.py
│       └── prod.py
├── core/
│   ├── tenancy/
│   │   ├── context.py          # Request ContextVar for tenant_id
│   │   ├── middleware.py       # Host resolution, Redis caching, RLS binding
│   │   ├── models.py           # TenantOwnedModel abstract base
│   │   ├── managers.py         # TenantScopedManager and UnscopedManager
│   │   ├── rls.py              # SQL helpers for RLS policies
│   │   └── migrations.py       # Custom migration operations for RLS
│   ├── sessions/               # Custom session engine and storage
│   ├── csrf/                   # Dynamic tenant-origin CSRF verification
│   ├── errors/                 # Standard RFC-9457 error envelope and DRF exception handler
│   ├── idempotency/            # Idempotency-Key validation, locks, and cache replay
│   ├── concurrency/            # Optimistic locking (ETag / If-Match / version)
│   ├── pagination/             # Base64 cursor pagination
│   ├── permissions/            # HasCapability, HasPermission, IsAudience
│   ├── audit/                  # Append-only AuditEvent model and helper
│   ├── outbox/                 # Transactional Outbox pattern and Celery publisher
│   ├── crypto/                 # Envelope encryption interface and dev provider
│   ├── throttling/             # Redis-backed tiered rate-limiters
│   ├── health/                 # /healthz and /readyz endpoints
│   └── testing/                # Isolation test harness and pytest fixtures
├── tenants/
│   ├── models.py               # Tenant, Domain, TenantConfig, Plan, Subscription
│   ├── capabilities.py         # Single source of truth Capability enum
│   ├── validators.py           # Configuration and fulfillment invariants
│   ├── services.py             # Provisioning, domain verification, status transitions
│   └── selectors.py            # Cached domain lookup, tenant queries
├── identity/
│   ├── models.py               # User (UUID, scoped unique constraints), Session, Role, Permission
│   ├── authentication.py       # Member, Admin, Platform DRF authenticators
│   ├── services.py             # Password hashing (Argon2id), session management, throttling
│   └── selectors.py            # User lookup scoped by tenant and audience
├── api/
│   └── v1/
│       ├── public/             # Public site endpoints and serializers
│       ├── member/             # Member portal endpoints and serializers
│       ├── admin/              # Hotel/Restaurant admin endpoints and serializers
│       └── platform/           # Platform super-admin endpoints and serializers
└── [domain_apps]/              # Skeleton domain apps (thin slice in catalog; others empty)
    ├── catalog/                # RoomType, Menu, Services (Slice: RoomType)
    ├── booking/                # Reservations, timeline, quotes (Skeleton)
    ├── dining/                 # Kitchen orders, tables, modifiers (Skeleton)
    ├── payments/               # Gateways, transactions, refunds (Skeleton)
    ├── members/                # Profiles, preferences, favorites (Slice: Profile)
    ├── crm/                    # Guest profiles, VIP tags (Skeleton)
    ├── support/                # Tickets, conversations (Skeleton)
    ├── inventory/              # Stock items, depletions, suppliers (Skeleton)
    ├── staffing/               # Staff roster, shifts (Skeleton)
    ├── reports/                # End of day, sales reports (Skeleton)
    ├── files/                  # Signed S3 uploads (Skeleton)
    ├── onboarding/             # Multi-step onboarding saga drafts (Skeleton)
    └── concierge/              # AI chatbot transcripts (Skeleton)
```

### Architectural Constraints & Boundary Enforcement
1. **Thin Views**: Views strictly validate inputs via DRF serializers, call a domain `service` (for mutations) or `selector` (for queries), and serialize outputs.
2. **Import Linter Rules**:
   - `core` cannot import from any domain app or `tenants`/`identity`.
   - Domain apps cannot import models or internal functions from other domain apps.
   - Cross-domain interactions occur strictly through public `services.py` or `selectors.py`.
   - `api/v1` views cannot execute database queries directly; they must call services/selectors.

---

## 3. Known Contract Problems & Proposed Resolutions

Below are the 9 contract discrepancies identified from `docs/api/*` and `tools/openapi/*`, with proposed solutions requiring your confirmation:

| # | Problem | Analysis | Proposed Resolution |
|---|---|---|---|
| **1** | **Pricing Examples Reconcile Failure** | • Booking: Room KES 84,000 + Add-ons KES 12,500 + Tax KES 15,440 displays total KES 97,440. But `84,000 + 12,500 + 15,440 = 111,940`. `84,000 × 1.16 = 97,440`, meaning add-ons were completely omitted from the total in the example.<br>• Dining: Items 320,000 + 184,000 minor = 504,000 minor with zero tax/service charge, while admin menu lists the dishes at KES 2,400 and KES 1,600 (240,000 and 160,000 minor). | **Establish One Authoritative Pricing Specification**:<br>1. All stored item rates and prices are **net (exclusive of tax)**.<br>2. `Subtotal = sum(Item Net × Qty) + sum(Add-ons Net)`.<br>3. `Tax Base = Subtotal - Discounts`.<br>4. Mandatory Kenya statutory rates: `VAT (16%)` and `Catering Levy (2%)` where applicable, plus optional `Service Charge (e.g. 5%)`.<br>5. `Total = Subtotal - Discounts + VAT + CateringLevy + ServiceCharge`. All rounding performed using Banker's Rounding (Round Half to Even) on minor integer units. |
| **2** | **Enumeration Risk in Order Tracking** | `GET /public/dining/orders/{orderId}` uses sequential IDs like `SH-1048`, allowing malicious scrapers to iterate order details across tenants. | **Introduce Unguessable Tracking Tokens**:<br>Change the public tracking route to `GET /api/v1/public/dining/orders/{trackingToken}` where `trackingToken` is a 128-bit URL-safe base64 string issued upon order creation. The sequential reference (`SH-1048`) remains for kitchen receipts and customer-facing display only. |
| **3** | **Booking Creation Instant "Confirmed" vs Async Payment** | `POST /public/bookings` immediately returns status `confirmed` with inline payment details, conflicting with asynchronous M-Pesa STK push and Card 3D-Secure redirects. | **Implement Two-Phase Reservation Saga**:<br>`POST /public/bookings` creates a reservation in `pending_payment` status with a 15-minute expiring inventory hold. The status transitions to `confirmed` only when payment succeeds via webhook or status query. An expired hold returns rooms to inventory. |
| **4** | **Kitchen Kanban Status Pipeline Limitation** | Status transitions `received → preparing → on-the-way → delivered` only apply to room service and fail for dine-in, takeaway, and delivery. | **Define Fulfillment-Specific Lifecycles**:<br>• `dine_in`: `received → preparing → ready → served → completed`<br>• `takeaway`: `received → preparing → ready_for_pickup → collected`<br>• `delivery`: `received → preparing → dispatched → delivered`<br>• `room_service`: `received → preparing → on_the_way → delivered`<br>All fulfillment types support terminal transition `cancelled`. |
| **5** | **Table QR Resolution Cache Staleness** | `GET /public/dining/tables/{qrToken}` is documented with `Cache-Control: CDN / 60s`. If staff rotate or revoke a QR token, customers would order to wrong/stale tables for a minute. | **Remove Shared Caching**:<br>Set `Cache-Control: private, no-cache, no-store, must-revalidate` or short TTL with `ETag` conditional validation. Token lookup is cached in Redis with instant invalidation on admin update. |
| **6** | **Concurrency Conflict HTTP Status Code** | Inventory specifies `409 VERSION_CONFLICT` whereas RFC 9110 specifies `412 Precondition Failed` for conditional `If-Match` failures. | **Standardize Cleanly**:<br>• Return **`412 PRECONDITION_FAILED`** when an incoming `If-Match: "<etag>"` or `If-Unmodified-Since` header does not match the current server state.<br>• Return **`409 VERSION_CONFLICT`** when a body-level optimistic concurrency check (`"version": 3`) encounters a collision during an atomic update. |
| **7** | **Inconsistent Capability Identifiers** | Inventory references `favorites`, `posQuickBilling`, `happyHourOffers`, `splitBill`, `printerRouting` alongside earlier baseline capabilities (`lodging`, `dining`, `experiences`, `loyalty`, `crm`, `aiConcierge`, `tableReservations`, `qrTableOrdering`). | **Single Authoritative Capability Enum**:<br>Merge all into one canonical `TenantCapability` enum (`tenants/capabilities.py`) shared across database models, schema validators, DRF permission classes, and OpenAPI definitions. |
| **8** | **Deferred Endpoints (Gap Analysis)** | Endpoints present in UI/Mock but omitted from Inventory: member notifications/referral, room types rate calendar, tables/QR CRUD, guest consent history, staff invites/roles, platform billing invoices. | **Explicit Deferral Contract**:<br>Document all missing endpoints in `docs/api/03-deferred-endpoints.md`. Implement only the thin vertical slice (Section 9) now; do not build deferred endpoints prematurely. |
| **9** | **Human-Readable vs Opaque Path Identifiers** | Endpoints such as `PATCH /admin/rooms/{roomNumber}/status` use mutable strings (`"Suite 204"`). | **Standardize on UUIDs for Internal Entities**:<br>All administrative and operational endpoints will use immutable UUID primary keys: `/admin/rooms/{roomId}/status`. Public marketing routes retain SEO-friendly slugs: `/stay/{slug}`. |

---

## 4. Step-by-Step Execution Plan

```mermaid
flowchart TD
    Step1["Step 1: Tooling & Skeleton<br/>(Docker, uv, Settings, CI, Health)"] --> Step2["Step 2: Tenancy Core<br/>(Tenant, Domain, RLS, ContextVar)<br/>★ REVIEW GATE"]
    Step2 --> Step3["Step 3: Identity, Sessions & CSRF<br/>(User, Host Cookies, Argon2id, CSRF)<br/>★ REVIEW GATE"]
    Step3 --> Step4["Step 4: Cross-Cutting Building Blocks<br/>(Errors, Idempotency, Concurrency, Outbox, Money)"]
    Step4 --> Step5["Step 5: Isolation Test Harness<br/>(URL Auto-Discovery, RLS Proof, Cross-Tenant)<br/>★ REVIEW GATE"]
    Step5 --> Step6["Step 6: Tenant Config & Platform<br/>(Public Config/Theme, Platform Tenants/Plans, Seeds)"]
    Step6 --> Step7["Step 7: Thin Vertical Slice<br/>(Catalog RoomType, Member Profile, OpenAPI Diff)"]
```

### Step 1: Tooling and Skeleton
* **Files to create/modify**:
  * `pyproject.toml`, `uv.lock`
  * `Makefile`, `.importlinter`, `.pre-commit-config.yaml`
  * `Dockerfile`, `docker-compose.yml`
  * `config/settings/{base,dev,test,prod}.py`, `config/urls.py`, `config/celery.py`, `config/asgi.py`, `config/wsgi.py`
  * `core/health/views.py`, `core/health/urls.py`
  * `core/logging/filters.py`, `core/logging/formatters.py`
  * `.github/workflows/ci.yml`
  * `docs/backend/README.md`
* **Verification**: `make lint`, `make typecheck`, `make test`, `manage.py check --deploy`.

### Step 2: Tenancy Core (★ REVIEW GATE)
* **Files to create/modify**:
  * `tenants/models.py` (`Tenant`, `Domain`, `TenantConfig`, `TenantConfigHistory`)
  * `tenants/capabilities.py`, `tenants/validators.py`
  * `core/tenancy/context.py`, `core/tenancy/middleware.py`
  * `core/tenancy/models.py` (`TenantOwnedModel`)
  * `core/tenancy/managers.py` (`TenantScopedManager`, `UnscopedManager`)
  * `core/tenancy/rls.py`, `core/tenancy/migrations.py`
  * `scripts/bootstrap_db_roles.sql`
  * `tests/tenants/test_tenancy_middleware.py`, `tests/tenants/test_rls_enforcement.py`
* **Verification**: Verify RLS blocks queries across tenants under non-owner DB user; verify tenant context binding and connection reuse safety.

### Step 3: Identity, Sessions, CSRF (★ REVIEW GATE)
* **Files to create/modify**:
  * `identity/models.py` (`User`, `Session`, `Role`, `Permission`)
  * `identity/authentication.py` (`MemberSessionAuthentication`, `AdminSessionAuthentication`, `PlatformSessionAuthentication`)
  * `identity/services.py`, `identity/selectors.py`
  * `core/csrf/middleware.py` (dynamic tenant origin validator)
  * `core/sessions/cookie_helpers.py` (`__Host-` cookie issuer and revoker)
  * `api/v1/public/auth_views.py`, `api/v1/member/auth_views.py`, `api/v1/admin/auth_views.py`, `api/v1/platform/auth_views.py`
  * `tests/identity/test_session_auth.py`, `tests/identity/test_csrf.py`, `tests/identity/test_audience_isolation.py`
* **Verification**: Cookie security attribute validation; timing-attack proof; cross-tenant credential isolation test.

### Step 4: Cross-Cutting Building Blocks
* **Files to create/modify**:
  * `core/errors/handlers.py`, `core/errors/catalog.py`
  * `core/idempotency/models.py`, `core/idempotency/decorators.py`
  * `core/concurrency/optimistic.py` (ETag and If-Match helpers)
  * `core/pagination/cursor.py`
  * `core/permissions/classes.py` (`HasCapability`, `HasPermission`, `IsAudience`)
  * `core/audit/models.py`, `core/audit/services.py`
  * `core/outbox/models.py`, `core/outbox/tasks.py`
  * `core/types/money.py`, `core/types/serializers.py`
  * `core/crypto/envelope.py`
  * `core/throttling/rates.py`
  * `core/files/storage.py`
  * Tests for all cross-cutting units.
* **Verification**: Unit tests covering idempotency deduplication, audit immutability, outbox dispatch, and currency minor arithmetic.

### Step 5: The Isolation Test Harness (★ REVIEW GATE)
* **Files to create/modify**:
  * `core/testing/fixtures.py` (Dual-tenant setup: Hotel A with lodging+dining, Restaurant B with dining-only, Platform user)
  * `core/testing/client.py` (Audience-specific Host/Cookie/CSRF test clients)
  * `tests/security/test_urlconf_isolation.py` (Auto-discovery matrix testing unauthenticated, wrong audience, tenant mismatch, cross-tenant ID leak, capability disabled, CSRF missing)
  * `tests/security/test_model_rls_coverage.py` (Inspects every `TenantOwnedModel` for RLS policy and composite indexes)
  * `tests/security/test_raw_sql_leakage.py` (Runs raw SQL as app role asserting zero rows under cross-tenant setting)
  * `tests/security/test_concurrency_race.py`
* **Verification**: Auto-discovery suite runs against all registered URLs and reports zero unannotated exemptions.

### Step 6: Tenant Config + Platform Foundations
* **Files to create/modify**:
  * `api/v1/public/tenant_views.py` (`PUB-TEN-001`, `PUB-TEN-002`)
  * `api/v1/platform/tenant_views.py` (`PLT-TEN-001`, `PLT-TEN-002`, `PLT-TEN-003`, `PLT-PLN-001`)
  * `tenants/management/commands/seed_demo.py` (Seeds "Starehe House", "Tenant B", "Seaside Kitchen", "Mixed Tenant")
  * Tests for config serialization, CDN headers, ETag validation, and platform tenant lifecycle updates.
* **Verification**: `seed_demo` runs idempotently; public config exposes no secret credentials; platform status change emits audit and outbox events.

### Step 7: One Thin Vertical Slice
* **Files to create/modify**:
  * `catalog/models.py` (`RoomType` with `TenantOwnedModel`, `lodging` capability)
  * `catalog/selectors.py`, `catalog/services.py`
  * `api/v1/public/catalog_views.py` (`GET /api/v1/public/rooms`, `GET /api/v1/public/rooms/{slug}`)
  * `members/models.py`, `members/selectors.py`, `members/services.py`
  * `api/v1/member/profile_views.py` (`GET /api/v1/member/profile`, `PATCH /api/v1/member/profile`)
  * `tools/frontend/proxy.conf.json` (Angular dev proxy configuration forwarding `/api` and `/auth` with Host preservation)
  * `tests/slice/test_catalog_slice.py`, `tests/slice/test_member_profile_slice.py`
  * Schema generation and automated diff against `tools/openapi/*`.
* **Verification**: The slice passes the isolation harness, passes the schema diff, passes N+1 query assertions, and is verified against Angular frontend payload contracts.

---

## 5. Architectural Risks & Mitigations

1. **Superuser RLS Bypass**: PostgreSQL documentation notes that superuser roles and table owners bypass Row-Level Security automatically.
   * *Mitigation*: The bootstrap script creates a distinct unprivileged role (`starehe_app`) without `BYPASSRLS` or table ownership. The test database configuration runs test transactions as `starehe_app`.
2. **Connection Leakage in PgBouncer Transaction Pooling**: If `set_config('app.tenant_id', ...)` leaks across connection reuse, Tenant B could see Tenant A's data.
   * *Mitigation*: `set_config` is executed with the `is_local = true` parameter inside an atomic transaction block. The isolation test suite explicitly tests sequential requests from different tenants executing over the exact same raw database connection.
3. **Async / Celery Context Leakage**: Async worker tasks might inherit leftover `ContextVar` values.
   * *Mitigation*: Celery task base class requires explicit `tenant_id` kwarg, clears contextvars on entry/exit, and sets database `app.tenant_id` per task execution.
4. **Cookie Domain Collision in Multi-Tenant Subdomains**: Setting cookies with a domain attribute (e.g. `domain=.getstarehe.com`) leaks sessions across subdomains.
   * *Mitigation*: All session cookies use the `__Host-` prefix, which browser engines enforce must have NO `Domain` attribute, `Secure = True`, and `Path = /`.

---

## 6. Open Questions for User Approval

1. **Workspace & Repo Structure**:
   * Current working directory is `/Users/kipyegondenis/Documents/personalProjects/getStareheBE` (an empty folder), while the Angular apps and discovery docs are in `/Users/kipyegondenis/Documents/personalProjects/getStarehe`.
   * *Question*: Should we initialize `getStareheBE` as the standalone backend repository (with root containing `backend/` or directly hosting `config/`, `core/`, etc.), or do you want the backend placed inside `../getStarehe/backend/`? (We recommend organizing directly in `getStareheBE` with `tools/openapi` and contracts referenced or synchronized).
2. **Payments Model Selection (D5)**:
   * Do you want the thin vertical slice foundation configured with:
     * **Option A**: Direct per-tenant payment gateway credentials (tenant handles their own M-Pesa/Stripe account).
     * **Option B**: Platform-managed payment aggregation with automated payout ledgers.
     * **Option C (Recommended)**: Hybrid schema supporting both via `PaymentGatewayAccount.mode`.
3. **Approval of Proposed Solutions to Contract Problems 1–9**:
   * Do you confirm the proposed resolutions for pricing calculation, order tracking tokens, two-phase booking, kitchen status lifecycles, and concurrency conflict status codes?
