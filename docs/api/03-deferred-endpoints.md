# Deferred Endpoints Specification (Subsequent Phases)

This document formalizes the endpoints identified from the four Angular applications (`public-site`, `member-portal`, `admin-dashboard`, `platform-admin`) and `tools/mock-api` that are deferred beyond the foundational slice.

In accordance with Phase 0 architectural rules, **no code** has been generated for these endpoints in the foundational slice. They will be implemented in their respective domain phases.

---

## 1. Member Portal (`member-portal`)

| Operation ID | Method | Path | Planned Domain | Description |
|---|---|---|---|---|
| `MBR-NTF-001` | `GET` | `/api/v1/member/notifications` | `members` | List personal in-app and push notifications |
| `MBR-NTF-002` | `PATCH` | `/api/v1/member/notifications/{id}/read` | `members` | Mark specific notification as read |
| `MBR-REF-001` | `GET` | `/api/v1/member/referral` | `loyalty` | Retrieve member referral link, code, and reward tier balance |
| `MBR-FAV-001` | `GET` | `/api/v1/member/favorites` | `members` | List bookmarked rooms and favorite menu items |
| `MBR-FAV-002` | `POST` | `/api/v1/member/favorites` | `members` | Add item to favorites |
| `MBR-FAV-003` | `DELETE` | `/api/v1/member/favorites/{id}` | `members` | Remove item from favorites |
| `MBR-CNS-001` | `GET` | `/api/v1/member/consent` | `identity` | Consent history, GDPR/DPA export, and privacy flags |

---

## 2. Public Site & Guest Engine (`public-site`)

| Operation ID | Method | Path | Planned Domain | Description |
|---|---|---|---|---|
| `PUB-CAL-001` | `GET` | `/api/v1/public/rooms/{slug}/rate-calendar` | `catalog` / `booking` | Daily availability and dynamic seasonal rates |
| `PUB-BKG-001` | `POST` | `/api/v1/public/bookings` | `booking` | Two-phase booking reservation saga (expiring 15m hold) |
| `PUB-ORD-001` | `GET` | `/api/v1/public/dining/orders/{trackingToken}` | `dining` | Unguessable tracking token order status lookup |
| `PUB-EXP-001` | `GET` | `/api/v1/public/experiences` | `catalog` | List bookable guest experiences and spa treatments |
| `PUB-TBL-001` | `GET` | `/api/v1/public/dining/tables/{qrToken}` | `dining` | Uncached table QR resolve with ETag validation |

---

## 3. Tenant Admin Dashboard (`admin-dashboard`)

| Operation ID | Method | Path | Planned Domain | Description |
|---|---|---|---|---|
| `ADM-TBL-001` | `GET` | `/api/v1/admin/dining/tables` | `dining` | List dining tables and current occupancy |
| `ADM-TBL-002` | `POST` | `/api/v1/admin/dining/tables` | `dining` | Provision new dining table and generate QR token |
| `ADM-TBL-003` | `POST` | `/api/v1/admin/dining/tables/{id}/rotate-qr` | `dining` | Rotate/revoke table QR code token immediately |
| `ADM-STF-001` | `GET` | `/api/v1/admin/staff` | `identity` / `staffing` | List property staff accounts, assigned roles, and shifts |
| `ADM-STF-002` | `POST` | `/api/v1/admin/staff/invite` | `identity` / `staffing` | Issue invitation email with role assignment |
| `ADM-HRS-001` | `GET` | `/api/v1/admin/tenant/opening-hours` | `tenants` | Retrieve opening hours per fulfillment type |
| `ADM-HRS-002` | `PUT` | `/api/v1/admin/tenant/opening-hours` | `tenants` | Update kitchen and delivery operating schedules |
| `ADM-REP-001` | `GET` | `/api/v1/admin/reports/daily-revenue` | `reports` | Daily revenue, occupancy rate, and RevPAR aggregations |

---

## 4. Platform Administration (`platform-admin`)

| Operation ID | Method | Path | Planned Domain | Description |
|---|---|---|---|---|
| `PLT-BLG-001` | `GET` | `/api/v1/platform/billing/invoices` | `payments` | SaaS subscription invoices and collection status |
| `PLT-FLG-001` | `GET` | `/api/v1/platform/feature-flags` | `tenants` | Global and tenant-specific feature flag overrides |
| `PLT-FLG-002` | `PATCH` | `/api/v1/platform/feature-flags/{key}` | `tenants` | Toggle feature flag with audit justification |
| `PLT-AUD-001` | `GET` | `/api/v1/platform/audit-logs` | `core` | Filter immutable platform audit trail entries |
