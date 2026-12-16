# Complete Multi-Tenant API Inventory (Phase 1 Draft)

## 1. Global Architectural Conventions & Contracts

### 1.1 Base URL & Path Namespaces
All API routes are grouped by audience namespace to ensure unambiguous authorization boundaries, distinct cookie sessions, and clear routing:
- **Public (Anonymous Guests)**: `/api/v1/public/**`
- **Member (Authenticated Guests)**: `/api/v1/member/**`
- **Admin (Hotel/Restaurant Staff)**: `/api/v1/admin/**`
- **Platform (Platform Super Admins)**: `/api/v1/platform/**`
- **Authentication**: `/auth/**`
- **Inbound Webhooks (Server-to-Server)**: `/webhooks/**`
- **Realtime Streams (Server-Sent Events)**: `/realtime/v1/**`

### 1.2 Multi-Tenant Derivation Rules (P3)
- **Public & Member Requests**: The backend derives the tenant **exclusively** from the verified HTTP `Host` header (matching custom domain or `*.getstarehe.com`). `X-Tenant-Id` is strictly a routing/diagnostic hint; the server ignores it for authorization.
- **Admin Requests**: The tenant is derived **exclusively** from verified claims inside the staff session cookie. Staff belonging to `tenant-starehe` cannot access data belonging to `tenant-mara`. Any request attempting to access a cross-tenant resource ID returns **`404 Not Found`** (zero enumeration).
- **Platform Admin Requests**: The platform control plane manages all tenants. Platform staff specify `{tenantId}` explicitly as a path parameter (e.g. `/api/v1/platform/tenants/{tenantId}/status`). The platform staff role and permission are authorized per request.

### 1.3 Tenant Capabilities & Fulfillment Gating (P4)
Every tenant possesses a set of capabilities (`lodging`, `dining`, `tableReservations`, `qrTableOrdering`, `posQuickBilling`, `happyHourOffers`, `splitBill`, `printerRouting`, `experiences`, `loyalty`, `crm`, `aiConcierge`).
- If an endpoint requires a capability that the active tenant has disabled (e.g. a dining-only tenant accessing room booking, or a tenant without loyalty accessing points redemption), the backend **must immediately reject the request with `403 Forbidden`** and machine error code `CAPABILITY_DISABLED`.
- Public catalog endpoints omit resources belonging to disabled capabilities.

### 1.4 Security & Session Model (P5)
- **Cookie Session Names**:
  - Member Session: `__Host-mbr_sid` (Host-only, HttpOnly, Secure, SameSite=Lax)
  - Admin Staff Session: `__Host-adm_sid` (Host-only, HttpOnly, Secure, SameSite=Lax)
  - Platform Staff Session: `__Host-plt_sid` (Host-only, HttpOnly, Secure, SameSite=Strict)
  - Double-Submit CSRF: `XSRF-TOKEN` cookie (readable by JS) paired with mandatory `X-XSRF-TOKEN` header on all mutating requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- **No Credentials in URLs**: Zero tokens, passwords, or session IDs in query strings.
- **Optimistic Concurrency**: Mutable resources support conditional updates using `If-Match: "<etag>"` or resource `version`. On conflict, the server returns `409 VERSION_CONFLICT`.
- **Idempotency**: All payment, booking creation, order submission, and status transition mutations support `Idempotency-Key: <UUIDv4>` with a 24-hour cache replay window.

### 1.5 Standard Formats & Data Types
- **Money**: Always represented as an integer of minor currency units alongside the ISO-4217 code:
  `{ "amountMinor": 2800000, "currency": "KES", "display": "KES 28,000" }`
- **Dates**: Calendar dates are ISO `YYYY-MM-DD` evaluated in the tenant's local timezone.
- **Timestamps**: Exact instants are ISO-8601 UTC strings (`YYYY-MM-DDTHH:mm:ss.sssZ`).
- **Phone Numbers**: Formatted strictly to E.164 (e.g. `+254700123456`).
- **Standard Error Envelope (RFC 9457 Aligned)**:
  ```json
  {
    "error": {
      "code": "INVALID_CREDENTIALS",
      "message": "We couldn't sign you in with those details.",
      "fields": [
        { "path": "password", "code": "TOO_SHORT", "message": "Password must be at least 8 characters." }
      ],
      "retryAfter": 900,
      "traceId": "req_01HP8S9Z82KQ"
    }
  }
  ```

---

## 2. Master API Inventory Table

| ID | Method | Path | Audience | Capability | Permission | Purpose | Called By | Provenance | Idempotent | Concurrency | Pagination | Cache Policy |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PUB-TEN-001** | `GET` | `/api/v1/public/tenant/config` | Public | None | None | Fetch active tenant branding, URLs, business type & capabilities | `public-site` → `TenantConfigService` | `code` | Yes | No | None | CDN / 300s |
| **PUB-TEN-002** | `GET` | `/api/v1/public/tenant/theme` | Public | None | None | Fetch tenant runtime CSS variables & typography tokens | `public-site` → `TenantThemeService` | `code` | Yes | No | None | CDN / 3600s |
| **PUB-CAT-001** | `GET` | `/api/v1/public/rooms` | Public | `lodging` | None | List published room types with basic specs & starting rates | `public-site` → `RoomsApi.getRooms` | `code` | Yes | No | None | CDN / 120s |
| **PUB-CAT-002** | `GET` | `/api/v1/public/rooms/search` | Public | `lodging` | None | Search available rooms for specific dates and guest counts | `public-site` → `RoomsApi.searchRooms` | `code` | Yes | No | None | No-cache |
| **PUB-CAT-003** | `GET` | `/api/v1/public/rooms/{slug}` | Public | `lodging` | None | Fetch full room details, amenities, gallery, policies | `public-site` → `RoomsApi.getRoomBySlug`| `code` | Yes | No | None | CDN / 300s |
| **PUB-CAT-004** | `GET` | `/api/v1/public/rooms/compare` | Public | `lodging` | None | Fetch multi-room comparison matrix by comma-separated IDs | `public-site` → `CompareStore` | `code` | Yes | No | None | CDN / 300s |
| **PUB-BKG-001** | `POST`| `/api/v1/public/bookings/quote` | Public | `lodging` | None | Compute authoritative price breakdown for dates, room & extras | `public-site` → `BookingFeatureWizard` | `ui` | Yes | No | None | No-cache |
| **PUB-BKG-002** | `POST`| `/api/v1/public/bookings` | Public | `lodging` | None | Create stay reservation hold/booking with guest contact | `public-site` → `BookingsApi.createBooking` | `code` | Yes (Header) | No | None | No-cache |
| **PUB-BKG-003** | `GET` | `/api/v1/public/bookings/{reference}` | Public | `lodging` | None | Retrieve confirmed booking summary by reference & token | `public-site` → `BookingsApi.getBooking` | `code` | Yes | ETag | None | No-cache |
| **PUB-BKG-004** | `GET` | `/api/v1/public/bookings/{reference}/calendar.ics` | Public | `lodging` | None | Generate and download iCalendar (.ics) stay invite | `public-site` → `buildCalendarInvite` | `code` | Yes | No | None | CDN / 3600s |
| **PUB-BKG-005** | `POST`| `/api/v1/public/bookings/{reference}/cancel-preview` | Public | `lodging` | None | Calculate refund amount and cancellation policy impact | `public-site` → `BookingFeatureConfirmation` | `proposed` | Yes | No | None | No-cache |
| **PUB-BKG-006** | `POST`| `/api/v1/public/bookings/{reference}/cancel` | Public | `lodging` | None | Execute guest booking cancellation | `public-site` → `BookingFeatureConfirmation` | `proposed` | Yes (Header) | If-Match | None | No-cache |
| **PUB-DIN-001** | `GET` | `/api/v1/public/dining/menu` | Public | `dining` | None | Fetch culinary menu items grouped by category with dietary tags | `public-site` → `DiningMenuApi.getMenu` | `code` | Yes | ETag | None | CDN / 60s |
| **PUB-DIN-002** | `POST`| `/api/v1/public/dining/orders` | Public | `dining` | None | Submit dining order with items, modifiers and fulfillment type | `public-site` → `OrdersApi.createOrder` | `code` | Yes (Header) | No | None | No-cache |
| **PUB-DIN-003** | `GET` | `/api/v1/public/dining/orders/{orderId}`| Public | `dining` | None | Track order status, ETA, and item lines by order ID | `public-site` → `OrdersApi.getOrder` | `code` | Yes | ETag | None | No-cache |
| **PUB-DIN-004** | `POST`| `/api/v1/public/dining/reservations` | Public | `tableReservations` | None | Book dining table reservation for party size, date and slot | `public-site` → `dining-feature-menu` | `ui` | Yes (Header) | No | None | No-cache |
| **PUB-DIN-005** | `GET` | `/api/v1/public/dining/tables/{qrToken}` | Public | `qrTableOrdering` | None | Resolve physical table number and station from scanned QR code | `public-site` → `dining-feature-cart` | `code` | Yes | No | None | CDN / 60s |
| **PUB-EXP-001** | `GET` | `/api/v1/public/experiences` | Public | `experiences` | None | List curated experiences and retreat activities by category | `public-site` → `ExperiencesApi.getExperiences` | `code` | Yes | ETag | None | CDN / 300s |
| **PUB-EXP-002** | `GET` | `/api/v1/public/experiences/{slug}` | Public | `experiences` | None | Fetch full experience itinerary, inclusions, and duration | `public-site` → `ExperiencesApi.getExperienceBySlug` | `code` | Yes | ETag | None | CDN / 300s |
| **PUB-PAY-001** | `POST`| `/api/v1/public/payments/initiate` | Public | None | None | Initiate M-Pesa STK push or Card PSP payment intent | `public-site` → `PaymentsApi.payOrder` | `code` | Yes (Header) | No | None | No-cache |
| **PUB-PAY-002** | `GET` | `/api/v1/public/payments/{paymentId}/status` | Public | None | None | Poll asynchronous status of payment transaction | `public-site` → `PaymentsApi` | `code` | Yes | No | None | No-cache |
| **PUB-PAY-003** | `POST`| `/api/v1/public/promo/validate` | Public | None | None | Validate promotional coupon code (e.g. STAREHE10) | `public-site` → `PaymentsApi.applyPromo` | `code` | Yes | No | None | No-cache |
| **PUB-CON-001** | `GET` | `/api/v1/public/concierge/transcript` | Public | `aiConcierge` | None | Fetch starter concierge prompt chips and transcript | `public-site` → `ConciergeApi.getTranscript` | `code` | Yes | No | None | No-cache |
| **PUB-CON-002** | `POST`| `/api/v1/public/concierge/messages` | Public | `aiConcierge` | None | Send guest prompt to AI concierge and receive streaming response | `public-site` → `ConciergeApi.reply` | `code` | No | No | None | No-cache |
| **AUTH-MEM-001**| `POST`| `/auth/member/login` | Public | None | None | Member sign-in via email/mobile and password | `member-portal` → `AuthService.loginMember` | `code` | No | No | None | No-cache |
| **AUTH-MEM-002**| `POST`| `/auth/member/register` | Public | None | None | Join member circle with profile details & marketing consent | `member-portal` → `AuthService.registerMember` | `code` | Yes (Header) | No | None | No-cache |
| **AUTH-MEM-003**| `POST`| `/auth/member/forgot-password` | Public | None | None | Non-leaky request for password reset link | `member-portal` → `AuthService.forgotPassword` | `code` | No | No | None | No-cache |
| **AUTH-MEM-004**| `POST`| `/auth/member/reset-password` | Public | None | None | Complete password reset using signed token | `member-portal` → `AuthService.resetPassword` | `code` | No | No | None | No-cache |
| **AUTH-MEM-005**| `POST`| `/auth/member/verify` | Public | None | None | Verify member email address using verification token | `member-portal` → `AuthService.verifyEmail` | `code` | Yes | No | None | No-cache |
| **AUTH-MEM-006**| `POST`| `/auth/member/mfa` | Public | None | None | Submit 6-digit MFA challenge code | `member-portal` → `AuthService.verifyMfa` | `code` | No | No | None | No-cache |
| **AUTH-MEM-007**| `GET` | `/auth/member/social/start` | Public | None | None | Start Google or Apple OAuth authorization flow | `member-portal` → `AuthService.startSocialLogin` | `code` | Yes | No | None | No-cache |
| **AUTH-MEM-008**| `POST`| `/auth/member/social/exchange` | Public | None | None | Exchange social grantCode for authenticated session | `member-portal` → `AuthService.exchangeSocialGrant` | `code` | No | No | None | No-cache |
| **AUTH-MEM-009**| `POST`| `/auth/member/refresh` | Member | None | None | Refresh ephemeral member JWT using refresh cookie | `member-portal` → `AuthService.refresh` | `code` | No | No | None | No-cache |
| **AUTH-MEM-010**| `POST`| `/auth/member/logout` | Member | None | None | Invalidate member session and clear cookies | `member-portal` → `AuthService.logout` | `code` | Yes | No | None | No-cache |
| **AUTH-MEM-011**| `GET` | `/auth/member/session` | Member | None | None | Verify active member session and return current user | `member-portal` → `AuthService.getSession` | `code` | Yes | No | None | No-cache |
| **MEM-DSH-001** | `GET` | `/api/v1/member/overview` | Member | None | None | Member dashboard aggregate (next stay, active order, points) | `member-portal` → `MemberStoreService` | `code` | Yes | ETag | None | No-cache |
| **MEM-BKG-001** | `GET` | `/api/v1/member/bookings` | Member | `lodging` | None | List stays explicitly linked to the current member in this property, including status and version | `member-portal` → `MemberStoreService.bookings` | `code` | Yes | Per row | Cursor | Private, no-store |
| **MEM-BKG-003** | `POST` | `/api/v1/member/bookings/link` | Member | `lodging` | None | Redeem `{code}` once for a checked-in stay; increments booking version. Email alone never grants access. | `MemberStoreService.linkStay` | `code` | No | ETag | None | Private, no-store |
| **MEM-BKG-004** | `POST` | `/api/v1/member/bookings/{id}/check-out` | Member | `lodging` | None | End own linked checked-in stay and move its assigned room to Cleaning atomically. No body. | `MemberStoreService.checkOut` | `code` | No | If-Match | None | Private, no-store |
| **MEM-BKG-002** | `POST`| `/api/v1/member/bookings/{id}/cancel` | Member | `lodging` | None | Cancel member booking subject to cancellation policies | `member-portal` → `MemberFeatureBookings` | `ui` | Yes (Header) | If-Match | None | No-cache |
| **MEM-ORD-001** | `GET` | `/api/v1/member/orders` | Member | `dining` | None | List member dining orders with item lines and live statuses | `member-portal` → `MemberStoreService.orders` | `code` | Yes | ETag | Cursor | No-cache |
| **MEM-ORD-002** | `POST`| `/api/v1/member/orders/{id}/reorder` | Member | `dining` | None | One-touch re-order of previous dining order | `member-portal` → `MemberStoreService` | `code` | Yes (Header) | No | None | No-cache |
| **MEM-LOY-001** | `GET` | `/api/v1/member/loyalty` | Member | `loyalty` | None | Member tier balance, progress, rewards catalog & points history | `member-portal` → `MemberStoreService` | `code` | Yes | ETag | None | No-cache |
| **MEM-LOY-002** | `POST`| `/api/v1/member/loyalty/rewards/{id}/redeem` | Member | `loyalty` | None | Redeem points for reward certificate or stay perk | `member-portal` → `MemberFeatureLoyalty` | `ui` | Yes (Header) | If-Match | None | No-cache |
| **MEM-PRF-001** | `GET` | `/api/v1/member/profile` | Member | None | None | Retrieve member personal profile, stay preferences, and consent | `member-portal` → `MemberStoreService.profile` | `code` | Yes | ETag | None | No-cache |
| **MEM-PRF-002** | `PATCH`| `/api/v1/member/profile` | Member | None | None | Update personal contact info, pillow preference, dietary needs | `member-portal` → `MemberFeatureProfile` | `code` | No | If-Match | None | No-cache |
| **MEM-PAY-001** | `GET` | `/api/v1/member/payments/methods` | Member | None | None | List saved tokenized credit/debit cards | `member-portal` → `MemberFeaturePayments` | `code` | Yes | No | None | No-cache |
| **MEM-PAY-002** | `DELETE`| `/api/v1/member/payments/methods/{id}` | Member | None | None | Remove saved payment method | `member-portal` → `MemberFeaturePayments` | `ui` | Yes | No | None | No-cache |
| **MEM-PAY-003** | `GET` | `/api/v1/member/invoices` | Member | None | None | List historical stay and dining invoices with download links | `member-portal` → `MemberFeaturePayments` | `code` | Yes | ETag | Cursor | No-cache |
| **MEM-FAV-001** | `GET` | `/api/v1/member/favorites` | Member | `favorites` | None | List saved stays, experiences, and comparisons | `member-portal` → `MemberFeatureFavorites` | `code` | Yes | ETag | None | No-cache |
| **MEM-FAV-002** | `POST`| `/api/v1/member/favorites` | Member | `favorites` | None | Add item to member saved favorites | `member-portal` → `MemberFeatureFavorites` | `ui` | Yes (Header) | No | None | No-cache |
| **MEM-FAV-003** | `DELETE`| `/api/v1/member/favorites/{id}` | Member | `favorites` | None | Remove item from member saved favorites | `member-portal` → `MemberFeatureFavorites` | `ui` | Yes | No | None | No-cache |
| **MEM-SUP-001** | `GET` | `/api/v1/member/support/tickets` | Member | None | None | List member support tickets and conversations | `member-portal` → `MemberFeatureSupport` | `code` | Yes | ETag | None | No-cache |
| **MEM-SUP-002** | `POST`| `/api/v1/member/support/tickets` | Member | None | None | Submit new support inquiry or special request | `member-portal` → `MemberFeatureSupport` | `ui` | Yes (Header) | No | None | No-cache |
| **MEM-SUP-003** | `POST`| `/api/v1/member/support/tickets/{id}/messages`| Member | None | None | Post message reply into existing support ticket thread | `member-portal` → `MemberFeatureSupport` | `code` | No | No | None | No-cache |
| **AUTH-ADM-001**| `POST`| `/auth/admin/login` | Public | None | None | Staff authentication via credentials | `admin-dashboard` → `AuthService.login` | `code` | No | No | None | No-cache |
| **AUTH-ADM-002**| `POST`| `/auth/admin/mfa` | Public | None | None | Staff 2FA authentication challenge | `admin-dashboard` → `AuthService` | `proposed` | No | No | None | No-cache |
| **AUTH-ADM-003**| `POST`| `/auth/admin/refresh` | Admin | None | None | Refresh staff session token | `admin-dashboard` → `AuthService` | `code` | No | No | None | No-cache |
| **AUTH-ADM-004**| `POST`| `/auth/admin/logout` | Admin | None | None | Invalidate staff session and clear cookies | `admin-dashboard` → `AuthService.logout` | `code` | Yes | No | None | No-cache |
| **AUTH-ADM-005**| `GET` | `/auth/admin/session` | Admin | None | None | Verify active staff session and permissions | `admin-dashboard` → `AuthService` | `code` | Yes | No | None | No-cache |
| **ADM-OVR-001** | `GET` | `/api/v1/admin/overview` | Admin | None | `overview:read` | Hotel overview KPIs (occupancy, RevPAR, ADR, revenue) | `admin-dashboard` → `AdminDataService.overview` | `code` | Yes | ETag | None | No-cache |
| **ADM-CAT-001** | `GET` | `/api/v1/admin/rooms/types` | Admin | `lodging` | `catalog.view` | List the property's room types, including drafts, and staff `canCreate` permission | `admin-dashboard` → `AdminDataService.roomTypes` | `code` | No | No | Cursor | No-store |
| **ADM-CAT-002** | `POST` | `/api/v1/admin/rooms/types` | Admin | `lodging` | `catalog.write` | Create a type from `name`, `description`, positive whole-KES rate in `basePriceMinor` and optional `isPublished` (default false) | `admin-dashboard` → `HotelAdminFeatureRooms` | `code` | Yes (Header) | ETag | None | No-cache |
| **ADM-ROM-001** | `GET` | `/api/v1/admin/rooms` | Admin | `lodging` | `rooms:read` | List all room units, room numbers, types and statuses | `admin-dashboard` → `AdminDataService.rooms` | `code` | Yes | ETag | None | No-cache |
| **ADM-ROM-002** | `POST`| `/api/v1/admin/rooms` | Admin | `lodging` | `rooms:write` | Add new room unit to inventory | `admin-dashboard` → `HotelAdminFeatureRooms` | `ui` | Yes (Header) | No | None | No-cache |
| **ADM-ROM-003** | `PATCH`| `/api/v1/admin/rooms/{roomNumber}/status` | Admin | `lodging` | `rooms:write` | Update room housekeeping status (Available, Cleaning, Occupied) | `admin-dashboard` → `mockBackend.updateRoomStatus` | `code` | No | If-Match | None | No-cache |
| **ADM-BKG-001** | `GET` | `/api/v1/admin/bookings` | Admin | `lodging` | `bookings:read` | List hotel bookings table with date, status, room filters | `admin-dashboard` → `AdminDataService.bookings` | `code` | Yes | ETag | Cursor | No-cache |
| **ADM-BKG-002** | `GET` | `/api/v1/admin/bookings/timeline` | Admin | `lodging` | `bookings:read` | Timeline matrix of rooms and bookings for date span | `admin-dashboard` → `AdminDataService.timeline` | `code` | Yes | ETag | None | No-cache |
| **ADM-BKG-003** | `POST`| `/api/v1/admin/bookings` | Admin | `lodging` | `bookings:write` | Create manual booking by front desk staff | `admin-dashboard` → `mockBackend.createBooking` | `code` | Yes (Header) | No | None | No-cache |
| **ADM-BKG-004** | `POST` | `/api/v1/admin/bookings/{id}/check-in` | Admin | `lodging` | `bookings:write` | Assign an available room via `{roomId}` (UUID); returns `linkCode` and `linkCodeExpiresAt` once, valid for 30 minutes | `AdminDataService.changeStay` | `code` | No | If-Match | None | Private, no-store |
| **ADM-BKG-005** | `POST` | `/api/v1/admin/bookings/{id}/link-code` | Admin | `lodging` | `bookings:write` | Replace the code for an unlinked checked-in stay, invalidating any prior code | `AdminDataService.changeStay` | `code` | No | If-Match | None | Private, no-store |
| **ADM-BKG-006** | `POST` | `/api/v1/admin/bookings/{id}/check-out` | Admin | `lodging` | `bookings:write` | No body. Atomically mark booking `checked_out` and assigned room `cleaning`, invalidate code, return updated booking with `roomId`, `roomVersion`, `roomStatus`. Staff must mark room available before reuse. | `AdminDataService.changeStay` | `code` | No | If-Match | None | Private, no-store |
| **ADM-KIT-001** | `GET` | `/api/v1/admin/kitchen/orders` | Admin | `dining` | `orders:read` | List active kitchen orders for Kanban board by station | `admin-dashboard` → `AdminDataService.kitchenOrders` | `code` | Yes | ETag | None | No-cache |
| **ADM-KIT-002** | `PATCH`| `/api/v1/admin/kitchen/orders/{id}/status` | Admin | `dining` | `orders:write` | Transition order status (preparing, ready, dispatch, delivered) | `admin-dashboard` → `mockBackend.updateKitchenOrderStatus` | `code` | No | If-Match | None | No-cache |
| **ADM-KIT-003** | `POST`| `/api/v1/admin/orders/{id}/receipt` | Admin | `posQuickBilling` | `orders:write` | Generate or regenerate thermal POS receipt | `admin-dashboard` → `mockBackend.createOrPrintReceipt` | `code` | Yes (Header) | No | None | No-cache |
| **ADM-KIT-004** | `POST`| `/api/v1/admin/orders/{id}/print` | Admin | `printerRouting` | `orders:write` | Fire order print job to target station printers (kitchen/bar) | `admin-dashboard` → `HotelAdminFeatureKitchen` | `ui` | Yes (Header) | No | None | No-cache |
| **ADM-TAB-001** | `GET` | `/api/v1/admin/tables` | Admin | `tableReservations` | `tables:read` | List physical restaurant tables, capacity and statuses | `admin-dashboard` → `AdminDataService.tables` | `code` | Yes | ETag | None | No-cache |
| **ADM-TAB-002** | `PATCH`| `/api/v1/admin/tables/{id}/status` | Admin | `tableReservations` | `tables:write` | Update table occupancy state (Available, Occupied, Reserved) | `admin-dashboard` → `mockBackend.updateTableStatus` | `code` | No | If-Match | None | No-cache |
| **ADM-TAB-003** | `GET` | `/api/v1/admin/reservations` | Admin | `tableReservations` | `reservations:read` | List scheduled dining table reservations | `admin-dashboard` → `AdminDataService.tableReservations` | `code` | Yes | ETag | Cursor | No-cache |
| **ADM-TAB-004** | `POST`| `/api/v1/admin/reservations` | Admin | `tableReservations` | `reservations:write`| Create table reservation by staff | `admin-dashboard` → `mockBackend.createReservation` | `code` | Yes (Header) | No | None | No-cache |
| **ADM-TAB-005** | `POST`| `/api/v1/admin/orders/{id}/bill/split` | Admin | `splitBill` | `orders:write` | Split or merge order bill across multiple payers | `admin-dashboard` → `mockBackend.splitBill` | `code` | Yes (Header) | If-Match | None | No-cache |
| **ADM-MNU-001** | `GET` | `/api/v1/admin/menu/items` | Admin | `dining` | `menu:read` | List menu dish items with cost, price, and modifier groups | `admin-dashboard` → `AdminDataService.menuItems` | `code` | Yes | ETag | None | No-cache |
| **ADM-MNU-002** | `POST`| `/api/v1/admin/menu/items` | Admin | `dining` | `menu:write` | Add new dish to menu catalog | `admin-dashboard` → `mockBackend.createMenuItem` | `code` | Yes (Header) | No | None | No-cache |
| **ADM-MNU-003** | `PUT` | `/api/v1/admin/menu/items/{id}` | Admin | `dining` | `menu:write` | Update dish details, price, recipe, allergens, modifiers | `admin-dashboard` → `HotelAdminFeatureMenu` | `ui` | Yes | If-Match | None | No-cache |
| **ADM-PRM-001** | `GET` | `/api/v1/admin/promotions/happy-hour` | Admin | `happyHourOffers` | `promotions:read` | List configured Happy Hour promotional schedules | `admin-dashboard` → `AdminDataService.happyHourOffers` | `code` | Yes | ETag | None | No-cache |
| **ADM-PRM-002** | `POST`| `/api/v1/admin/promotions/happy-hour` | Admin | `happyHourOffers` | `promotions:write`| Create Happy Hour discount schedule | `admin-dashboard` → `mockBackend.createHappyHourOffer`| `code` | Yes (Header) | No | None | No-cache |
| **ADM-PRM-003** | `GET` | `/api/v1/admin/promotions/combos` | Admin | `happyHourOffers` | `promotions:read` | List combo packaged offerings at discounted rates | `admin-dashboard` → `AdminDataService.comboOffers` | `code` | Yes | ETag | None | No-cache |
| **ADM-SRV-001** | `GET` | `/api/v1/admin/services` | Admin | `experiences` | `services:read` | List services catalog items with status (draft/published) | `admin-dashboard` → `AdminDataService.services` | `code` | Yes | ETag | None | No-cache |
| **ADM-SRV-002** | `POST`| `/api/v1/admin/services` | Admin | `experiences` | `services:write` | Create service / spa / transfer offering | `admin-dashboard` → `mockBackend.createService` | `code` | Yes (Header) | No | None | No-cache |
| **ADM-SRV-003** | `POST`| `/api/v1/admin/services/{id}/publish` | Admin | `experiences` | `services:write` | Toggle service published status | `admin-dashboard` → `mockBackend.publishService` | `code` | Yes (Header) | If-Match | None | No-cache |
| **ADM-STF-001** | `GET` | `/api/v1/admin/staff/roster` | Admin | None | `staff:read` | List staff employees directory and roles | `admin-dashboard` → `AdminDataService.staffRoster` | `code` | Yes | ETag | None | No-cache |
| **ADM-STF-002** | `GET` | `/api/v1/admin/staff/shifts` | Admin | None | `staff:read` | List staff shift schedule | `admin-dashboard` → `AdminDataService.staffShifts` | `code` | Yes | ETag | None | No-cache |
| **ADM-STF-003** | `POST`| `/api/v1/admin/staff/shifts` | Admin | None | `staff:write` | Schedule staff shift assignment | `admin-dashboard` → `HotelAdminFeatureStaff` | `ui` | Yes (Header) | No | None | No-cache |
| **ADM-SUP-001** | `GET` | `/api/v1/admin/suppliers` | Admin | None | `suppliers:read` | List vendors and supplier profiles | `admin-dashboard` → `AdminDataService.suppliers` | `code` | Yes | ETag | None | No-cache |
| **ADM-SUP-002** | `POST`| `/api/v1/admin/suppliers/purchase-orders` | Admin | None | `suppliers:write`| Create purchase order for supplier | `admin-dashboard` → `mockBackend.createPurchaseOrder`| `code` | Yes (Header) | No | None | No-cache |
| **ADM-INV-001** | `GET` | `/api/v1/admin/inventory` | Admin | None | `inventory:read` | List inventory ingredients stock levels and status | `admin-dashboard` → `AdminDataService.inventory` | `code` | Yes | ETag | None | No-cache |
| **ADM-INV-002** | `GET` | `/api/v1/admin/inventory/depletions` | Admin | None | `inventory:read` | List depletion log audit entries from orders | `admin-dashboard` → `AdminDataService.inventoryDepletions` | `code` | Yes | ETag | Cursor | No-cache |
| **ADM-TRX-001** | `GET` | `/api/v1/admin/transactions` | Admin | None | `payments:read` | Financial transactions ledger across M-Pesa, Card, Cash | `admin-dashboard` → `AdminDataService.transactions` | `code` | Yes | ETag | Cursor | No-cache |
| **ADM-TRX-002** | `POST`| `/api/v1/admin/transactions/{id}/refund` | Admin | None | `payments:refund`| Approve refund with mandatory staff reason | `admin-dashboard` → `mockBackend.approveRefund` | `code` | Yes (Header) | If-Match | None | No-cache |
| **ADM-GST-001** | `GET` | `/api/v1/admin/guests` | Admin | `crm` | `guests:read` | Guest CRM profiles with VIP tier, spend and stay counts | `admin-dashboard` → `AdminDataService.guests` | `code` | Yes | ETag | Cursor | No-cache |
| **ADM-GST-002** | `POST`| `/api/v1/admin/guests` | Admin | `crm` | `guests:write` | Add guest profile manually | `admin-dashboard` → `mockBackend.createGuest` | `code` | Yes (Header) | No | None | No-cache |
| **ADM-RPT-001** | `GET` | `/api/v1/admin/reports/end-of-day` | Admin | None | `reports:read` | End of Day closing report (sales, tax, cash, cards, depletions)| `admin-dashboard` → `mockBackend.getEndOfDayReport` | `code` | Yes | ETag | None | No-cache |
| **ADM-RPT-002** | `GET` | `/api/v1/admin/reports/server-sales` | Admin | `dining` | `reports:read` | Sales performance breakdown by server/waiter | `admin-dashboard` → `mockBackend.getServerSales` | `code` | Yes | ETag | None | No-cache |
| **ADM-RPT-003** | `GET` | `/api/v1/admin/reports/overview` | Admin | None | `reports:read` | Channel mix and occupancy report metrics | `admin-dashboard` → `mockBackend.getReports` | `code` | Yes | ETag | None | No-cache |
| **ADM-SET-001** | `GET` | `/api/v1/admin/settings/brand` | Admin | None | `settings:read` | Read brand tokens, logo, wordmark, policies, opening hours | `admin-dashboard` → `AdminDataService.brandConfig` | `code` | Yes | ETag | None | No-cache |
| **ADM-SET-002** | `PUT` | `/api/v1/admin/settings/brand` | Admin | None | `settings:write`| Update property brand styling, policies, payment credentials | `admin-dashboard` → `mockBackend.updateBrandSettings` | `code` | Yes | If-Match | None | No-cache |
| **AUTH-PLT-001**| `POST`| `/auth/platform/login` | Public | None | None | Platform super-admin authentication | `platform-admin` → `PlatformAuthService.login` | `code` | No | No | None | No-cache |
| **AUTH-PLT-002**| `POST`| `/auth/platform/mfa` | Public | None | None | Platform staff hardware or TOTP 2FA challenge | `platform-admin` → `PlatformAuthService` | `proposed` | No | No | None | No-cache |
| **AUTH-PLT-003**| `POST`| `/auth/platform/step-up` | Platform | None | None | Step-up auth verification for high-risk actions (suspend) | `platform-admin` → `PlatformAuthService` | `proposed` | No | No | None | No-cache |
| **AUTH-PLT-004**| `POST`| `/auth/platform/logout` | Platform | None | None | Invalidate platform super-admin session | `platform-admin` → `PlatformAuthService.logout` | `code` | Yes | No | None | No-cache |
| **AUTH-PLT-005**| `GET` | `/auth/platform/session` | Platform | None | None | Verify platform session and retrieve roles & permissions | `platform-admin` → `PlatformAuthService` | `code` | Yes | No | None | No-cache |
| **PLT-OVR-001** | `GET` | `/api/v1/platform/overview` | Platform | None | `platform:read` | Platform control plane KPIs (active tenants, MRR, uptime) | `platform-admin` → `PlatformAdminDataService.overview` | `code` | Yes | ETag | None | No-cache |
| **PLT-TEN-001** | `GET` | `/api/v1/platform/tenants` | Platform | None | `tenants:read` | Platform tenants directory with filters (status, plan, type) | `platform-admin` → `PlatformAdminDataService.tenants` | `code` | Yes | ETag | Cursor | No-cache |
| **PLT-TEN-002** | `GET` | `/api/v1/platform/tenants/{tenantId}` | Platform | None | `tenants:read` | Single tenant detailed contract, domains, usage, owner info | `platform-admin` → `PlatformAdminDataService` | `code` | Yes | ETag | None | No-cache |
| **PLT-TEN-003** | `PATCH`| `/api/v1/platform/tenants/{tenantId}/status`| Platform | None | `tenants:suspend`| Update lifecycle status (active, suspended) with mandatory reason | `platform-admin` → `mockBackend.updateTenantStatus` | `code` | No | If-Match | None | No-cache |
| **PLT-TEN-004** | `PUT` | `/api/v1/platform/tenants/{tenantId}/plan` | Platform | None | `billing:write` | Upgrade or downgrade tenant subscription plan tier | `platform-admin` → `mockBackend.updateTenantPlan` | `code` | Yes | If-Match | None | No-cache |
| **PLT-TEN-005** | `PUT` | `/api/v1/platform/tenants/{tenantId}/features` | Platform | None | `tenants:write` | Update tenant feature flags (aiConcierge, dining, loyalty) | `platform-admin` → `mockBackend.updateTenantFeatures` | `code` | Yes | If-Match | None | No-cache |
| **PLT-ONB-001** | `GET` | `/api/v1/platform/onboarding/drafts/{id}` | Platform | None | `onboarding:read` | Retrieve onboarding wizard draft by draft ID | `platform-admin` → `mockBackend.getOnboardingDraft` | `code` | Yes | ETag | None | No-cache |
| **PLT-ONB-002** | `POST`| `/api/v1/platform/onboarding/drafts` | Platform | None | `onboarding:write`| Save or update multi-step onboarding wizard draft | `platform-admin` → `mockBackend.saveOnboardingDraft` | `code` | Yes (Header) | No | None | No-cache |
| **PLT-ONB-003** | `GET` | `/api/v1/platform/onboarding/subdomains/check` | Platform | None | `onboarding:read` | Validate subdomain availability, DNS collisions & reserved words | `platform-admin` → `mockBackend.checkSubdomainAvailability` | `code` | Yes | No | None | No-cache |
| **PLT-ONB-004** | `POST`| `/api/v1/platform/onboarding/provision` | Platform | None | `tenants:create`| Launch tenant provisioning saga and generate owner invitation | `platform-admin` → `mockBackend.provisionTenantFromOnboarding` | `code` | Yes (Header) | No | None | No-cache |
| **PLT-PLN-001** | `GET` | `/api/v1/platform/plans` | Platform | None | `plans:read` | List platform subscription pricing plans catalog | `platform-admin` → `PlatformAdminDataService.plans` | `code` | Yes | ETag | None | CDN / 3600s |
| **PLT-ANL-001** | `GET` | `/api/v1/platform/analytics/usage` | Platform | None | `usage:read` | Aggregate cross-tenant platform usage, API traffic & booking mix | `platform-admin` → `PlatformAdminFeatureAnalytics` | `code` | Yes | ETag | None | No-cache |
| **PLT-SUP-001** | `GET` | `/api/v1/platform/support/conversations` | Platform | None | `support:read` | List open support tickets across all tenants | `platform-admin` → `PlatformAdminDataService.supportConversations` | `code` | Yes | ETag | Cursor | No-cache |
| **PLT-SUP-002** | `POST`| `/api/v1/platform/support/conversations/{id}/messages` | Platform | None | `support:write` | Send operator reply to tenant support ticket | `platform-admin` → `mockBackend.addSupportMessage` | `code` | No | No | None | No-cache |
| **PLT-SYS-001** | `GET` | `/api/v1/platform/system/settings` | Platform | None | `platform:admin` | Read platform system configuration (base domains, limits) | `platform-admin` → `PlatformAdminFeatureSystemSettings` | `code` | Yes | ETag | None | No-cache |
| **PLT-AUD-001** | `GET` | `/api/v1/platform/audit-logs` | Platform | None | `audit:read` | Read immutable platform audit event logs | `platform-admin` → `PlatformAuthService.auditLogs` | `code` | Yes | No | Cursor | No-cache |
| **PUB-UPL-001** | `POST`| `/api/v1/public/files/signed-upload` | Public | None | None | Request presigned upload URL for guest attachment | `public-site` → File Upload | `proposed` | Yes (Header) | No | None | No-cache |
| **ADM-UPL-001** | `POST`| `/api/v1/admin/files/signed-upload` | Admin | None | `files:upload` | Request presigned upload URL for room photos / dish images | `admin-dashboard` → File Upload | `proposed` | Yes (Header) | No | None | No-cache |
| **ADM-EXP-001** | `POST`| `/api/v1/admin/exports` | Admin | None | `reports:export` | Trigger asynchronous CSV/PDF report export job | `admin-dashboard` → Reports | `proposed` | Yes (Header) | No | None | No-cache |
| **ADM-EXP-002** | `GET` | `/api/v1/admin/exports/{jobId}` | Admin | None | `reports:export` | Check export job status and fetch temporary download URL | `admin-dashboard` → Reports | `proposed` | Yes | No | None | No-cache |
| **WH-PAY-001** | `POST`| `/webhooks/payments/mpesa` | Server | None | None | Inbound Safaricom Daraja M-Pesa STK push result webhook | Server Backend | `code` | Yes (External) | No | None | No-cache |
| **WH-PAY-002** | `POST`| `/webhooks/payments/stripe` | Server | None | None | Inbound Stripe webhook (payment_intent.succeeded, etc.) | Server Backend | `code` | Yes (External) | No | None | No-cache |
| **RT-STM-001** | `GET` | `/realtime/v1/stream` | Multi | None | Token / Session | Server-Sent Events stream for kitchen orders, tracking, alerts | Apps → Realtime SSE | `code` | Yes | No | None | No-cache |

---

## 3. Detailed Endpoint Cards (Representative Sample Data from Design)

### 3.1 Public: `POST /api/v1/public/bookings` (PUB-BKG-002)
- **Summary**: Creates a confirmed lodging reservation with guest details, selected dates, room type, add-ons, and payment guarantee.
- **Business Rules**:
  - Requires `lodging` capability.
  - Server must verify room availability for the requested `checkIn` to `checkOut` dates.
  - Client totals are ignored; server computes authoritative pricing (`subtotal`, `taxRate: 0.16`, `serviceCharge: 0.05`).
  - Generates immutable booking reference formatted as `SH-YYYY-XXXX` (e.g. `SH-2026-0482`).
- **Headers**:
  - `Idempotency-Key`: UUIDv4 string (mandatory).
  - `X-XSRF-TOKEN`: CSRF token string.
- **Request Body JSON**:
  ```json
  {
    "roomSlug": "the-ocean-suite",
    "checkIn": "2026-11-20",
    "checkOut": "2026-11-23",
    "guests": { "adults": 2, "children": 0 },
    "guestDetails": {
      "firstName": "Amelia",
      "lastName": "Reed",
      "email": "amelia.reed@example.com",
      "phone": "+254700123456",
      "specialRequests": "Feather-free pillows, ocean view terrace"
    },
    "addOnIds": ["airport-transfer", "sunset-dhow"],
    "payment": {
      "method": "mpesa",
      "phone": "+254700123456"
    }
  }
  ```
- **Success Response (`201 Created`)**:
  - Header: `Location: /api/v1/public/bookings/SH-2026-0482`
  - Body:
    ```json
    {
      "reference": "SH-2026-0482",
      "tenantId": "tenant-starehe",
      "status": "confirmed",
      "roomTitle": "The Ocean Suite",
      "roomSlug": "the-ocean-suite",
      "datesDisplay": "20–23 Nov 2026",
      "nights": 3,
      "guests": { "adults": 2, "children": 0, "display": "2 adults" },
      "pricing": {
        "nightlyRateMinor": 2800000,
        "nights": 3,
        "roomTotalMinor": 8400000,
        "addOnsTotalMinor": 1250000,
        "taxMinor": 1544000,
        "totalAmountMinor": 9744000,
        "currency": "KES",
        "displayTotal": "KES 97,440"
      },
      "freeCancellationUntil": "2026-11-17",
      "calendarInviteUrl": "/api/v1/public/bookings/SH-2026-0482/calendar.ics",
      "createdAt": "2026-11-16T14:30:00.000Z"
    }
    ```
- **Error Codes**:
  - `400 INVALID_DATES`: Check-out must be after check-in; minimum 1 night.
  - `403 CAPABILITY_DISABLED`: Tenant does not offer lodging.
  - `409 ROOM_UNAVAILABLE`: Room type is sold out for requested dates.
  - `422 PAYMENT_DECLINED`: Initial payment authorization failed.

---

### 3.2 Public: `POST /api/v1/public/dining/orders` (PUB-DIN-002)
- **Summary**: Places a dining culinary order with fulfillment details (dine-in table, takeaway, delivery, room-service).
- **Business Rules**:
  - Requires `dining` capability.
  - Invariant: `room_service` strictly requires both `lodging` and `dining` capabilities.
  - Dining-only venues permit `dine_in`, `takeaway`, and `delivery`.
  - Dispatches kitchen ticket to appropriate station (`kitchen`, `bar`, `grill`).
- **Request Body JSON**:
  ```json
  {
    "fulfillmentType": "room_service",
    "roomNumber": "Suite 204",
    "tableId": null,
    "guestName": "Amelia Reed",
    "guestContact": "+254700123456",
    "deliveryNotes": "Please ring door bell once arrived",
    "items": [
      {
        "menuItemId": "dish-catch-1",
        "quantity": 1,
        "modifiers": [
          { "group": "Doneness", "choice": "Medium rare" },
          { "group": "Side", "choice": "Coconut rice" }
        ]
      },
      {
        "menuItemId": "dish-harvest-bowl-1",
        "quantity": 1,
        "modifiers": []
      }
    ],
    "paymentMethod": "M-Pesa"
  }
  ```
- **Success Response (`201 Created`)**:
  - Body:
    ```json
    {
      "orderId": "SH-1048",
      "tenantId": "tenant-starehe",
      "status": "received",
      "statusStep": 1,
      "fulfillmentType": "room_service",
      "location": "Suite 204",
      "estimatedArrival": "Arriving in 15–20 minutes · Suite 204",
      "items": [
        { "title": "Swahili grilled catch", "quantity": 1, "unitPriceMinor": 320000 },
        { "title": "Garden harvest bowl", "quantity": 1, "unitPriceMinor": 184000 }
      ],
      "totalAmountMinor": 504000,
      "currency": "KES",
      "trackingUrl": "/order/SH-1048/tracking"
    }
    ```

---

### 3.3 Admin: `PATCH /api/v1/admin/kitchen/orders/{id}/status` (ADM-KIT-002)
- **Summary**: Advances kitchen order through the preparation Kanban pipeline.
- **State Machine Transitions**:
  - `new` → `preparing`
  - `preparing` → `ready`
  - `ready` → `on_the_way`
  - `on_the_way` → `delivered`
- **Headers**:
  - `If-Match`: "<etag>" (optimistic concurrency).
  - `X-XSRF-TOKEN`: CSRF header.
- **Request Body**:
  `{ "status": "preparing" }`
- **Success Response (`200 OK`)**:
  Returns updated `KitchenOrderRecord` with updated timestamp.

---

### 3.4 Platform: `PATCH /api/v1/platform/tenants/{tenantId}/status` (PLT-TEN-003)
- **Summary**: Super-admin suspension or reactivation of a tenant organization.
- **Security & Multi-Tenant**:
  - Explicit `{tenantId}` path parameter.
  - Permission required: `tenants:suspend`.
  - Mandatory audit reason (minimum 5 characters).
  - Automatically emits immutable audit log entry into `PLT-AUD-001`.
- **Request Body**:
  `{ "status": "suspended", "reason": "Delinquent payment cycle exceeding 60 days past due." }`
- **Success Response (`200 OK`)**:
  ```json
  {
    "id": "tenant-mara",
    "name": "Mara Haven",
    "status": "suspended",
    "updatedAt": "2026-11-24T12:00:00.000Z",
    "auditEventId": "aud_01HP8T928ZK"
  }
  ```
