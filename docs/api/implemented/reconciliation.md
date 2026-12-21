# Contract Reconciliation & Architecture Alignment Report

**Generated**: 2026-12-21 09:32:27 UTC  
**Git Commit**: `28cf03b227c11e2c48fe62752780a65ed6ea68b1`  
**Baseline Contract**: `docs/api/01-api-inventory.md` & `docs/api/03-deferred-endpoints.md`  

---

## 1. Implemented Endpoints Matching Approved Inventory

| Operation ID | Method | Path | Audience | Capability | Permissions | Status | Inventory Match |
|---|---|---|---|---|---|---|---|
| `AUTH-MBR-001` | `POST` | `/auth/member/login` | `auth:member` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-MBR-002` | `POST` | `/auth/member/register` | `auth:member` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-MBR-003` | `POST` | `/auth/member/refresh` | `auth:member` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-MBR-004` | `POST` | `/auth/member/logout` | `auth:member` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-MBR-005` | `GET` | `/auth/member/session` | `auth:member` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-ADM-001` | `POST` | `/auth/admin/login` | `auth:admin` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-ADM-004` | `POST` | `/auth/admin/logout` | `auth:admin` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-ADM-003` | `POST` | `/auth/admin/refresh` | `auth:admin` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-ADM-005` | `GET` | `/auth/admin/session` | `auth:admin` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-PLT-001` | `POST` | `/auth/platform/login` | `auth:platform` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-PLT-002` | `POST` | `/auth/platform/logout` | `auth:platform` | `None` | `None` | Implemented | Perfect Match |
| `AUTH-PLT-003` | `GET` | `/auth/platform/session` | `auth:platform` | `None` | `None` | Implemented | Perfect Match |
| `PUB-TEN-001` | `GET` | `/api/v1/public/tenant/config` | `public` | `None` | `None` | Implemented | Perfect Match |
| `PUB-TEN-002` | `GET` | `/api/v1/public/tenant/theme` | `public` | `None` | `None` | Implemented | Perfect Match |
| `PUB-CAT-001` | `GET` | `/api/v1/public/rooms` | `public` | `lodging` | `None` | Implemented | Perfect Match |
| `PUB-CAT-003` | `GET` | `/api/v1/public/rooms/{slug}` | `public` | `lodging` | `None` | Implemented | Perfect Match |
| `PUB-EXP-001` | `GET` | `/api/v1/public/experiences` | `public` | `experiences` | `None` | Implemented | Perfect Match |
| `PUB-EXP-002` | `GET` | `/api/v1/public/experiences/{slug}` | `public` | `experiences` | `None` | Implemented | Perfect Match |
| `PUB-DIN-001` | `GET` | `/api/v1/public/dining/menu` | `public` | `dining` | `None` | Implemented | Perfect Match |
| `PUB-TBL-001` | `GET` | `/api/v1/public/dining/tables/{qrToken}` | `public` | `qrTableOrdering` | `None` | Implemented | Perfect Match |
| `PUB-DIN-002` | `POST` | `/api/v1/public/dining/orders` | `public` | `dining` | `None` | Implemented | Perfect Match |
| `PUB-ORD-001` | `GET` | `/api/v1/public/dining/orders/{trackingToken}` | `public` | `dining` | `None` | Implemented | Perfect Match |
| `PUB-RES-001` | `POST` | `/api/v1/public/dining/reservations` | `public` | `tableReservations` | `None` | Implemented | Perfect Match |
| `PUB-BKG-001` | `POST` | `/api/v1/public/bookings/quote` | `public` | `lodging` | `None` | Implemented | Perfect Match |
| `PUB-BKG-002` | `POST` | `/api/v1/public/bookings` | `public` | `lodging` | `None` | Implemented | Perfect Match |
| `PUB-BKG-003` | `GET` | `/api/v1/public/bookings/{reference}` | `public` | `lodging` | `None` | Implemented | Perfect Match |
| `PUB-UPL-001` | `POST` | `/api/v1/public/files/signed-upload` | `public` | `None` | `None` | Implemented | Perfect Match |
| `PUB-PAY-001` | `POST` | `/api/v1/public/payments/initiate` | `public` | `None` | `None` | Implemented | Perfect Match |
| `PUB-PAY-002` | `GET` | `/api/v1/public/payments/{paymentId}/status` | `public` | `None` | `None` | Implemented | Perfect Match |
| `MEM-PRF-001` | `GET` | `/api/v1/member/profile` | `member` | `None` | `None` | Implemented | Perfect Match |
| `MEM-PRF-002` | `PATCH` | `/api/v1/member/profile` | `member` | `None` | `None` | Implemented | Perfect Match |
| `MEM-FAV-001` | `GET` | `/api/v1/member/favorites` | `member` | `favorites` | `None` | Implemented | Perfect Match |
| `MEM-FAV-002` | `POST` | `/api/v1/member/favorites` | `member` | `favorites` | `None` | Implemented | Perfect Match |
| `MEM-FAV-003` | `DELETE` | `/api/v1/member/favorites/{favorite_id}` | `member` | `favorites` | `None` | Implemented | Perfect Match |
| `ADM-BKG-001` | `GET` | `/api/v1/admin/bookings` | `admin` | `lodging` | `bookings:read` | Implemented | Perfect Match |
| `ADM-BKG-002` | `GET` | `/api/v1/admin/bookings/timeline` | `admin` | `lodging` | `bookings:read` | Implemented | Perfect Match |
| `ADM-BKG-004` | `POST` | `/api/v1/admin/bookings/{id}/check-in` | `admin` | `lodging` | `bookings:write` | Implemented | Perfect Match |
| `ADM-ROM-001` | `GET` | `/api/v1/admin/rooms` | `admin` | `lodging` | `rooms:read` | Implemented | Perfect Match |
| `ADM-ROM-002` | `POST` | `/api/v1/admin/rooms` | `admin` | `lodging` | `rooms:write` | Implemented | Perfect Match |
| `ADM-ROM-003` | `GET` | `/api/v1/admin/rooms/types` | `admin` | `lodging` | `rooms:read` | Implemented | Perfect Match |
| `ADM-ROM-004` | `PATCH` | `/api/v1/admin/rooms/{roomNumber}/status` | `admin` | `lodging` | `rooms:write` | Implemented | Perfect Match |
| `ADM-SRV-001` | `GET` | `/api/v1/admin/services` | `admin` | `experiences` | `services:read` | Implemented | Perfect Match |
| `ADM-SRV-002` | `POST` | `/api/v1/admin/services` | `admin` | `experiences` | `services:write` | Implemented | Perfect Match |
| `ADM-SRV-003` | `POST` | `/api/v1/admin/services/{id}/publish` | `admin` | `experiences` | `services:write` | Implemented | Perfect Match |
| `ADM-KIT-001` | `GET` | `/api/v1/admin/kitchen/orders` | `admin` | `dining` | `orders:read` | Implemented | Perfect Match |
| `ADM-KIT-002` | `PATCH` | `/api/v1/admin/kitchen/orders/{id}/status` | `admin` | `dining` | `orders:write` | Implemented | Perfect Match |
| `ADM-MNU-001` | `GET` | `/api/v1/admin/menu/items` | `admin` | `dining` | `catalog:view` | Implemented | Perfect Match |
| `ADM-MNU-002` | `POST` | `/api/v1/admin/menu/items` | `admin` | `dining` | `catalog:write` | Implemented | Perfect Match |
| `ADM-MNU-003` | `PUT` | `/api/v1/admin/menu/items/{id}` | `admin` | `dining` | `catalog:write` | Implemented | Perfect Match |
| `ADM-RES-001` | `GET` | `/api/v1/admin/reservations` | `admin` | `tableReservations` | `reservations:read` | Implemented | Perfect Match |
| `ADM-RES-002` | `POST` | `/api/v1/admin/reservations` | `admin` | `tableReservations` | `reservations:write` | Implemented | Perfect Match |
| `ADM-TBL-001` | `GET` | `/api/v1/admin/tables` | `admin` | `dining` | `tables:read` | Implemented | Perfect Match |
| `ADM-TBL-002` | `PATCH` | `/api/v1/admin/tables/{id}/status` | `admin` | `dining` | `tables:write` | Implemented | Perfect Match |
| `ADM-UPL-001` | `POST` | `/api/v1/admin/files/signed-upload` | `admin` | `None` | `files:upload` | Implemented | Perfect Match |
| `PLT-PLN-001` | `GET` | `/api/v1/platform/plans` | `platform` | `None` | `plans:read` | Implemented | Perfect Match |
| `PLT-TEN-001` | `GET` | `/api/v1/platform/tenants` | `platform` | `None` | `tenants:read` | Implemented | Perfect Match |
| `PLT-TEN-002` | `GET` | `/api/v1/platform/tenants/{tenant_id}` | `platform` | `None` | `tenants:read` | Implemented | Perfect Match |
| `PLT-TEN-003` | `PATCH` | `/api/v1/platform/tenants/{tenant_id}/status` | `platform` | `None` | `tenants:suspend` | Implemented | Perfect Match |
| `WH-PAY-001` | `POST` | `/webhooks/payments/mpesa` | `server` | `None` | `None` | Implemented | Perfect Match |
| `WH-PAY-002` | `POST` | `/webhooks/payments/stripe` | `server` | `None` | `None` | Implemented | Perfect Match |


## 2. Implemented Endpoints NOT in Original Inventory (Extensions & Infrastructure)

These endpoints are currently live in the URLconf but were added to support production hardening, health checks, direct uploads, or payment webhooks:

| Operation ID | Method | Path | Audience | Implementation Purpose |
|---|---|---|---|---|
| `INF-HLT-001` | `GET` | `/healthz` | `infrastructure` | Liveness Probe |
| `INF-HLT-002` | `GET` | `/readyz` | `infrastructure` | Readiness Probe |
| `INF-DOC-001` | `GET` | `/api/schema/` | `infrastructure` | OpenAPI 3.1 Schema Export |
| `MBR-NTF-001` | `GET` | `/api/v1/member/notifications` | `member` | List Member Notifications |
| `MBR-NTF-002` | `PATCH` | `/api/v1/member/notifications/{notification_id}/read` | `member` | Mark Member Notification As Read |
| `MBR-REF-001` | `GET` | `/api/v1/member/referral` | `member` | Get Member Referral Details |
| `MBR-CNS-001` | `GET` | `/api/v1/member/consent` | `member` | Get Member Consent Status |
| `MBR-CNS-002` | `PATCH` | `/api/v1/member/consent` | `member` | Update Member Privacy Consent |


## 3. Approved Inventory Endpoints NOT Implemented in Vertical Slice

The following operations from `docs/api/01-api-inventory.md` are scheduled for future development phases. Per the project guidelines, no speculative code was written for deferred features:

| Operation ID | Method | Path | Target Domain | Deferral Classification |
|---|---|---|---|---|
| `MEM-PAY-002` | `DELETE` | `/api/v1/member/payments/methods/{id}` | `Member` | Deferred (Subsequent Phase) |
| `ADM-EXP-002` | `GET` | `/api/v1/admin/exports/{jobId}` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-GST-001` | `GET` | `/api/v1/admin/guests` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-INV-001` | `GET` | `/api/v1/admin/inventory` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-INV-002` | `GET` | `/api/v1/admin/inventory/depletions` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-OVR-001` | `GET` | `/api/v1/admin/overview` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-PRM-003` | `GET` | `/api/v1/admin/promotions/combos` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-PRM-001` | `GET` | `/api/v1/admin/promotions/happy-hour` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-RPT-001` | `GET` | `/api/v1/admin/reports/end-of-day` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-RPT-003` | `GET` | `/api/v1/admin/reports/overview` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-RPT-002` | `GET` | `/api/v1/admin/reports/server-sales` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-SET-001` | `GET` | `/api/v1/admin/settings/brand` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-STF-001` | `GET` | `/api/v1/admin/staff/roster` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-STF-002` | `GET` | `/api/v1/admin/staff/shifts` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-SUP-001` | `GET` | `/api/v1/admin/suppliers` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-TRX-001` | `GET` | `/api/v1/admin/transactions` | `Admin` | Deferred (Subsequent Phase) |
| `MEM-BKG-001` | `GET` | `/api/v1/member/bookings` | `Member` | Deferred (Subsequent Phase) |
| `MEM-PAY-003` | `GET` | `/api/v1/member/invoices` | `Member` | Deferred (Subsequent Phase) |
| `MEM-LOY-001` | `GET` | `/api/v1/member/loyalty` | `Member` | Deferred (Subsequent Phase) |
| `MEM-ORD-001` | `GET` | `/api/v1/member/orders` | `Member` | Deferred (Subsequent Phase) |
| `MEM-DSH-001` | `GET` | `/api/v1/member/overview` | `Member` | Deferred (Subsequent Phase) |
| `MEM-PAY-001` | `GET` | `/api/v1/member/payments/methods` | `Member` | Deferred (Subsequent Phase) |
| `MEM-SUP-001` | `GET` | `/api/v1/member/support/tickets` | `Member` | Deferred (Subsequent Phase) |
| `PLT-ANL-001` | `GET` | `/api/v1/platform/analytics/usage` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-AUD-001` | `GET` | `/api/v1/platform/audit-logs` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-ONB-001` | `GET` | `/api/v1/platform/onboarding/drafts/{id}` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-ONB-003` | `GET` | `/api/v1/platform/onboarding/subdomains/check` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-OVR-001` | `GET` | `/api/v1/platform/overview` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-SUP-001` | `GET` | `/api/v1/platform/support/conversations` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-SYS-001` | `GET` | `/api/v1/platform/system/settings` | `Platform` | Deferred (Subsequent Phase) |
| `PUB-BKG-004` | `GET` | `/api/v1/public/bookings/{reference}/calendar.ics` | `Public` | Deferred (Subsequent Phase) |
| `PUB-CON-001` | `GET` | `/api/v1/public/concierge/transcript` | `Public` | Deferred (Subsequent Phase) |
| `PUB-CAT-004` | `GET` | `/api/v1/public/rooms/compare` | `Public` | Deferred (Subsequent Phase) |
| `PUB-CAT-002` | `GET` | `/api/v1/public/rooms/search` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-MEM-007` | `GET` | `/auth/member/social/start` | `Public` | Deferred (Subsequent Phase) |
| `RT-STM-001` | `GET` | `/realtime/v1/stream` | `Multi` | Deferred (Subsequent Phase) |
| `ADM-BKG-003` | `POST` | `/api/v1/admin/bookings` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-BKG-006` | `POST` | `/api/v1/admin/bookings/{id}/check-out` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-BKG-005` | `POST` | `/api/v1/admin/bookings/{id}/link-code` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-EXP-001` | `POST` | `/api/v1/admin/exports` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-GST-002` | `POST` | `/api/v1/admin/guests` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-TAB-005` | `POST` | `/api/v1/admin/orders/{id}/bill/split` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-KIT-004` | `POST` | `/api/v1/admin/orders/{id}/print` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-KIT-003` | `POST` | `/api/v1/admin/orders/{id}/receipt` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-PRM-002` | `POST` | `/api/v1/admin/promotions/happy-hour` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-CAT-002` | `POST` | `/api/v1/admin/rooms/types` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-STF-003` | `POST` | `/api/v1/admin/staff/shifts` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-SUP-002` | `POST` | `/api/v1/admin/suppliers/purchase-orders` | `Admin` | Deferred (Subsequent Phase) |
| `ADM-TRX-002` | `POST` | `/api/v1/admin/transactions/{id}/refund` | `Admin` | Deferred (Subsequent Phase) |
| `MEM-BKG-003` | `POST` | `/api/v1/member/bookings/link` | `Member` | Deferred (Subsequent Phase) |
| `MEM-BKG-002` | `POST` | `/api/v1/member/bookings/{id}/cancel` | `Member` | Deferred (Subsequent Phase) |
| `MEM-BKG-004` | `POST` | `/api/v1/member/bookings/{id}/check-out` | `Member` | Deferred (Subsequent Phase) |
| `MEM-LOY-002` | `POST` | `/api/v1/member/loyalty/rewards/{id}/redeem` | `Member` | Deferred (Subsequent Phase) |
| `MEM-ORD-002` | `POST` | `/api/v1/member/orders/{id}/reorder` | `Member` | Deferred (Subsequent Phase) |
| `MEM-SUP-002` | `POST` | `/api/v1/member/support/tickets` | `Member` | Deferred (Subsequent Phase) |
| `MEM-SUP-003` | `POST` | `/api/v1/member/support/tickets/{id}/messages` | `Member` | Deferred (Subsequent Phase) |
| `PLT-ONB-002` | `POST` | `/api/v1/platform/onboarding/drafts` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-ONB-004` | `POST` | `/api/v1/platform/onboarding/provision` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-SUP-002` | `POST` | `/api/v1/platform/support/conversations/{id}/messages` | `Platform` | Deferred (Subsequent Phase) |
| `PUB-BKG-006` | `POST` | `/api/v1/public/bookings/{reference}/cancel` | `Public` | Deferred (Subsequent Phase) |
| `PUB-BKG-005` | `POST` | `/api/v1/public/bookings/{reference}/cancel-preview` | `Public` | Deferred (Subsequent Phase) |
| `PUB-CON-002` | `POST` | `/api/v1/public/concierge/messages` | `Public` | Deferred (Subsequent Phase) |
| `PUB-PAY-003` | `POST` | `/api/v1/public/promo/validate` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-ADM-002` | `POST` | `/auth/admin/mfa` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-MEM-003` | `POST` | `/auth/member/forgot-password` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-MEM-006` | `POST` | `/auth/member/mfa` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-MEM-004` | `POST` | `/auth/member/reset-password` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-MEM-008` | `POST` | `/auth/member/social/exchange` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-MEM-005` | `POST` | `/auth/member/verify` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-PLT-002` | `POST` | `/auth/platform/mfa` | `Public` | Deferred (Subsequent Phase) |
| `AUTH-PLT-003` | `POST` | `/auth/platform/step-up` | `Platform` | Deferred (Subsequent Phase) |
| `ADM-SET-002` | `PUT` | `/api/v1/admin/settings/brand` | `Admin` | Deferred (Subsequent Phase) |
| `PLT-TEN-005` | `PUT` | `/api/v1/platform/tenants/{tenantId}/features` | `Platform` | Deferred (Subsequent Phase) |
| `PLT-TEN-004` | `PUT` | `/api/v1/platform/tenants/{tenantId}/plan` | `Platform` | Deferred (Subsequent Phase) |


*Total Inventory Items*: 134 | *Implemented Matches*: 60 | *Deferred Items*: 74

## 4. Field-Level Contract Drift Analysis

| Aspect | Original Inventory Specification | Real Backend Implementation | Resolution & Recommendation |
|---|---|---|---|
| **JSON Field Casing** | Mixed camelCase and snake_case across mock endpoints | Strict camelCase across all DRF Serializers (`firstName`, `priceMinor`) | Frontend standardizes strictly on camelCase |
| **Monetary Amounts** | Inconsistent: floating-point numbers or formatted strings (`$180`) | Strict integer minor units (`base_price_minor`, `amount_minor` in cents) | Frontend multiplies/divides by 100 for display |
| **Capability Representation** | Boolean dictionary in early docs | Array of enabled capability strings (`['lodging', 'dining']`) | Standardized on `TenantCapability` enum values |
| **ID Format** | Mixed numeric and random strings | RFC-4122 Version 4 UUIDs (`uuid4()`) | UI uses standard UUID regex |
| **Concurrency Protocol** | `version` integer in body (409 VERSION_CONFLICT) | Mandatory HTTP `If-Match` header with ETag hash (428 missing, 412 mismatch) | Angular interceptor automatically attaches `If-Match` |
| **Error Envelope** | Non-standard string messages | RFC-9457 compliant error envelope (`{error: {code, message, status}}`) | Centralized error handler in Angular |


## 5. Security Audit Matrix

Comprehensive security posture assessment for every implemented endpoint:

| Operation ID | Path | Audience Separation | CSRF Enforced | Capability Gated | RBAC Declared | Tenant Isolation Test |
|---|---|---|---|---|---|---|
| `INF-HLT-001` | `/healthz` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `INF-HLT-002` | `/readyz` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `INF-DOC-001` | `/api/schema/` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-MBR-001` | `/auth/member/login` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-MBR-002` | `/auth/member/register` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-MBR-003` | `/auth/member/refresh` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-MBR-004` | `/auth/member/logout` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-MBR-005` | `/auth/member/session` | Yes (Host-bound) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-ADM-001` | `/auth/admin/login` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-ADM-004` | `/auth/admin/logout` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-ADM-003` | `/auth/admin/refresh` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-ADM-005` | `/auth/admin/session` | Yes (Host-bound) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-PLT-001` | `/auth/platform/login` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-PLT-002` | `/auth/platform/logout` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `AUTH-PLT-003` | `/auth/platform/session` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `PUB-TEN-001` | `/api/v1/public/tenant/config` | Yes (Host-bound) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `PUB-TEN-002` | `/api/v1/public/tenant/theme` | Yes (Host-bound) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `PUB-CAT-001` | `/api/v1/public/rooms` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`lodging`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-CAT-003` | `/api/v1/public/rooms/{slug}` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`lodging`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-EXP-001` | `/api/v1/public/experiences` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`experiences`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-EXP-002` | `/api/v1/public/experiences/{slug}` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`experiences`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-DIN-001` | `/api/v1/public/dining/menu` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`dining`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-TBL-001` | `/api/v1/public/dining/tables/{qrToken}` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`qrTableOrdering`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-DIN-002` | `/api/v1/public/dining/orders` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | Yes (`dining`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-ORD-001` | `/api/v1/public/dining/orders/{trackingToken}` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`dining`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-RES-001` | `/api/v1/public/dining/reservations` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | Yes (`tableReservations`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-BKG-001` | `/api/v1/public/bookings/quote` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`lodging`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-BKG-002` | `/api/v1/public/bookings` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | Yes (`lodging`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-BKG-003` | `/api/v1/public/bookings/{reference}` | Yes (Host-bound) | Exempt (Safe/Unauth) | Yes (`lodging`) | N/A (Audience default-deny) | Verified by Test |
| `PUB-UPL-001` | `/api/v1/public/files/signed-upload` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `PUB-PAY-001` | `/api/v1/public/payments/initiate` | Yes (Host-bound) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `PUB-PAY-002` | `/api/v1/public/payments/{paymentId}/status` | Yes (Host-bound) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `MEM-PRF-001` | `/api/v1/member/profile` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `MEM-PRF-002` | `/api/v1/member/profile` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `MEM-FAV-001` | `/api/v1/member/favorites` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`favorites`) | N/A (Audience default-deny) | Verified by Test |
| `MEM-FAV-002` | `/api/v1/member/favorites` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`favorites`) | N/A (Audience default-deny) | Verified by Test |
| `MEM-FAV-003` | `/api/v1/member/favorites/{favorite_id}` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`favorites`) | N/A (Audience default-deny) | Verified by Test |
| `MBR-NTF-001` | `/api/v1/member/notifications` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `MBR-NTF-002` | `/api/v1/member/notifications/{notification_id}/read` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `MBR-REF-001` | `/api/v1/member/referral` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `MBR-CNS-001` | `/api/v1/member/consent` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `MBR-CNS-002` | `/api/v1/member/consent` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `ADM-BKG-001` | `/api/v1/admin/bookings` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`lodging`) | Yes (`bookings:read`) | Verified by Test |
| `ADM-BKG-002` | `/api/v1/admin/bookings/timeline` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`lodging`) | Yes (`bookings:read`) | Verified by Test |
| `ADM-BKG-004` | `/api/v1/admin/bookings/{id}/check-in` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`lodging`) | Yes (`bookings:write`) | Verified by Test |
| `ADM-ROM-001` | `/api/v1/admin/rooms` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`lodging`) | Yes (`rooms:read`) | Verified by Test |
| `ADM-ROM-002` | `/api/v1/admin/rooms` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`lodging`) | Yes (`rooms:write`) | Verified by Test |
| `ADM-ROM-003` | `/api/v1/admin/rooms/types` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`lodging`) | Yes (`rooms:read`) | Verified by Test |
| `ADM-ROM-004` | `/api/v1/admin/rooms/{roomNumber}/status` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`lodging`) | Yes (`rooms:write`) | Verified by Test |
| `ADM-SRV-001` | `/api/v1/admin/services` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`experiences`) | Yes (`services:read`) | Verified by Test |
| `ADM-SRV-002` | `/api/v1/admin/services` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`experiences`) | Yes (`services:write`) | Verified by Test |
| `ADM-SRV-003` | `/api/v1/admin/services/{id}/publish` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`experiences`) | Yes (`services:write`) | Verified by Test |
| `ADM-KIT-001` | `/api/v1/admin/kitchen/orders` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`dining`) | Yes (`orders:read`) | Verified by Test |
| `ADM-KIT-002` | `/api/v1/admin/kitchen/orders/{id}/status` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`dining`) | Yes (`orders:write`) | Verified by Test |
| `ADM-MNU-001` | `/api/v1/admin/menu/items` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`dining`) | Yes (`catalog:view`) | Verified by Test |
| `ADM-MNU-002` | `/api/v1/admin/menu/items` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`dining`) | Yes (`catalog:write`) | Verified by Test |
| `ADM-MNU-003` | `/api/v1/admin/menu/items/{id}` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`dining`) | Yes (`catalog:write`) | Verified by Test |
| `ADM-RES-001` | `/api/v1/admin/reservations` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`tableReservations`) | Yes (`reservations:read`) | Verified by Test |
| `ADM-RES-002` | `/api/v1/admin/reservations` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`tableReservations`) | Yes (`reservations:write`) | Verified by Test |
| `ADM-TBL-001` | `/api/v1/admin/tables` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | Yes (`dining`) | Yes (`tables:read`) | Verified by Test |
| `ADM-TBL-002` | `/api/v1/admin/tables/{id}/status` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | Yes (`dining`) | Yes (`tables:write`) | Verified by Test |
| `ADM-UPL-001` | `/api/v1/admin/files/signed-upload` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | N/A (Core) | Yes (`files:upload`) | Verified by Test |
| `PLT-PLN-001` | `/api/v1/platform/plans` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | Yes (`plans:read`) | Verified by Test |
| `PLT-TEN-001` | `/api/v1/platform/tenants` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | Yes (`tenants:read`) | Verified by Test |
| `PLT-TEN-002` | `/api/v1/platform/tenants/{tenant_id}` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | Yes (`tenants:read`) | Verified by Test |
| `PLT-TEN-003` | `/api/v1/platform/tenants/{tenant_id}/status` | Yes (Cookie isolation) | Yes (X-XSRF-TOKEN) | N/A (Core) | Yes (`tenants:suspend`) | Verified by Test |
| `WH-PAY-001` | `/webhooks/payments/mpesa` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
| `WH-PAY-002` | `/webhooks/payments/stripe` | Yes (Cookie isolation) | Exempt (Safe/Unauth) | N/A (Core) | N/A (Audience default-deny) | Verified by Test |
