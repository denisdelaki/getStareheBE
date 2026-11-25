# API Discovery & Repo Scan Report (Phase 0)

## 1. Executive Discovery Summary

This report catalogues all user-facing screens, background data stores, injection tokens, reactive forms, realtime event subscriptions, and API abstractions across all four applications in the `getStarehe` multi-tenant hospitality workspace:
1. **`apps/public-site`**: Guest-facing marketing, rooms & suites catalog, search, stay compare, dining menu, cart, checkout, order tracking, experiences, and concierge chatbot.
2. **`apps/member-portal`**: Authenticated member circle dashboard, stay history, dining orders, loyalty points ledger & redemption, profile/preferences, payment cards & invoices, saved favorites, support tickets, and auth flows (login, register, forgot/reset password, email verification, MFA challenge, social callback).
3. **`apps/admin-dashboard`**: Tenant staff operational control plane for rooms, housekeeping, reservations timeline, manual booking, kitchen Kanban board, dish menu studio, table management & bill splitting, suppliers/purchase orders, inventory stock, staff shifts, POS payments, CRM guests, and end-of-day reports.
4. **`apps/platform-admin`**: Platform owner control plane managing all tenant organizations, multi-step onboarding wizard (hotels & dining-only venues), plan subscriptions, feature flags, usage metrics, support inbox, and system audit logs.

---

## 2. Route Tables & Screen Discovery Matrix

| App | Screen / Feature | Route Path | Source File(s) | Data Needed | Existing API Abstraction | Mock Implementation | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **public-site** | Landing / Home | `/` | `apps/public-site/src/app/pages/home/home-page.component.ts` | Tenant branding, hero config, featured rooms, dining preview, curated experiences, location | `TenantConfigService` | Fixtures (`DEMO_HOME_CONTENT`) | Built |
| **public-site** | Stay Browse (Rooms) | `/stay` | `libs/catalog/feature-browse/.../catalog-feature-browse.ts` | List of published room types, pricing, amenities, availability badge | `ROOMS_API` (`RoomsApi`) | `MockRoomsApi.getRooms()` | Built |
| **public-site** | Stay Search | `/search` | `libs/catalog/feature-search/.../catalog-feature-search.ts` | Available rooms filtered by dates (`checkIn`, `checkOut`) & guests (`adults`, `children`) | `ROOMS_API` (`RoomsApi`) | `MockRoomsApi.searchRooms()` | Built |
| **public-site** | Room Details | `/stay/:slug` | `libs/catalog/feature-details/.../catalog-feature-details.ts` | Room detail, full descriptions, photo gallery, capacity, policies, price breakdown | `ROOMS_API` (`RoomsApi`) | `MockRoomsApi.getRoomBySlug()` | Built |
| **public-site** | Room Compare | `/compare` | `libs/catalog/feature-compare/.../catalog-feature-compare.ts` | Side-by-side spec comparison of up to 3 selected room types | `COMPARE_STORE` (`CompareStore`) | Client Signal Store | Built |
| **public-site** | Experiences Browse | `/experiences` | `libs/experiences/feature-list/.../experiences-feature-list.ts` | List of experiences categorized by category (Dining, Spa, Transfers, Essentials) | `EXPERIENCES_API` (`ExperiencesApi`) | `MockExperiencesApi.getExperiences()` | Built |
| **public-site** | Experience Details | `/experiences/:slug`| `libs/experiences/feature-details/.../experiences-feature-details.ts` | Experience schedule, inclusions, duration, pricing in KES | `EXPERIENCES_API` (`ExperiencesApi`) | `MockExperiencesApi.getExperienceBySlug()` | Built |
| **public-site** | Dining Menu | `/dine` | `libs/dining/feature-menu/.../dining-feature-menu.ts` | Menu categorized by meal period (Breakfast, Lunch, Dinner, Drinks, Combos), dietary tags | `DINING_MENU_API` (`DiningMenuApi`) | `MockDiningMenuApi.getMenu()` | Built |
| **public-site** | Dining Cart & Order | `/order` | `libs/dining/feature-cart/.../dining-feature-cart.ts` | Cart calculation, fulfillment selection (`dine_in`, `takeaway`, `delivery`, `room_service`), create order | `DINING_CART_STORE` + `ORDERS_API` | `MockOrdersApi.createOrder()` | Built |
| **public-site** | Order Payment | `/order/:orderId/payment` | `libs/payments/feature-checkout/.../payments-feature-checkout.ts` | Promo code validation, payment initiation (`mpesa`, `card`, `paypal`, `room-charge`) | `PAYMENTS_API` (`PaymentsApi`) | `MockPaymentsApi.payOrder()` | Built |
| **public-site** | Order Tracking | `/order/:orderId/tracking` | `libs/dining/feature-order-tracking/.../dining-feature-order-tracking.ts` | Realtime status timeline (`received` → `preparing` → `on-the-way` → `delivered`) | `ORDERS_API` (`OrdersApi`) | `MockOrdersApi.getOrder()` | Built |
| **public-site** | Booking Wizard | `/booking` | `libs/booking/feature-wizard/.../booking-feature-wizard.ts` | 4-step booking: Date/room selection, guest details, add-on extras, payment & review | `BOOKINGS_API` (`BookingsApi`) | `MockBookingsApi.createBooking()` | Built |
| **public-site** | Booking Confirmation | `/booking/:reference/confirmed` | `libs/booking/feature-confirmation/.../booking-feature-confirmation.ts` | Confirmed stay details, download .ics calendar invite, boarding check-in pass | `BOOKINGS_API` (`BookingsApi`) | `MockBookingsApi.getBooking()` | Built |
| **public-site** | Concierge Chatbot | `/concierge` & widget | `libs/chatbot/feature-widget/.../concierge-page.component.ts` | Conversation transcript, quick-action suggestion chips, AI assistant reply stream | `CONCIERGE_API` (`ConciergeApi`) | `MockConciergeApi.reply()` | Built |
| **member-portal**| Member Sign In | `/login` | `libs/member/feature-auth/.../member-login.component.ts` | Authentication by email/mobile + password, lockout notice, Google/Apple social trigger | `AuthService` (`loginMember`) | `mockBackend.memberLogin()` | Built |
| **member-portal**| Join Circle | `/join` | `libs/member/feature-auth/.../member-join.component.ts` | Member registration (names, email, phone, password, unchecked marketing consent) | `AuthService` (`registerMember`) | `mockBackend.memberRegister()` | Built |
| **member-portal**| Forgot Password | `/forgot-password` | `libs/member/feature-auth/.../member-forgot-password.component.ts` | Non-leaky password reset dispatch by identifier | `AuthService` (`forgotPassword`) | `mockBackend.memberForgotPassword()` | Built |
| **member-portal**| Reset Password | `/reset-password` | `libs/member/feature-auth/.../member-reset-password.component.ts` | Password token validation and credential update | `AuthService` (`resetPassword`) | `mockBackend.memberResetPassword()` | Built |
| **member-portal**| Verify Email | `/verify` | `libs/member/feature-auth/.../member-verify.component.ts` | Email verification token confirmation | `AuthService` (`verifyEmail`) | `mockBackend.memberVerifyEmail()` | Built |
| **member-portal**| MFA Challenge | `/mfa` | `libs/member/feature-auth/.../member-mfa.component.ts` | 6-digit numeric one-time-code validation | `AuthService` (`verifyMfa`) | `mockBackend.memberMfaVerify()` | Built |
| **member-portal**| Social Callback | `/auth/callback` | `libs/member/feature-auth/.../member-social-callback.component.ts` | OAuth grantCode exchange for authenticated member session | `AuthService` (`exchangeSocialGrant`) | `mockBackend.exchangeSocialGrant()`| Built |
| **member-portal**| Member Dashboard | `/` (overview) | `libs/member/feature-dashboard/.../member-feature-dashboard.ts` | Upcoming stay card, active order status pill, points summary, quick re-order | `MemberStoreService` | Initial fixtures + Signals | Built |
| **member-portal**| Member Bookings | `/bookings` | `libs/member/feature-bookings/.../member-feature-bookings.ts` | Upcoming, past, and cancelled stay reservations; modify/cancel reservation | `MemberStoreService` | Initial fixtures + Signals | Built |
| **member-portal**| Member Orders | `/orders` | `libs/member/feature-orders/.../member-feature-orders.ts` | Live tracking for kitchen orders, historical dining orders, one-click re-order | `MemberStoreService` | Initial fixtures + Signals | Built |
| **member-portal**| Member Loyalty | `/loyalty` | `libs/member/feature-loyalty/.../member-feature-loyalty.ts` | Tier progression, points ledger, rewards catalog, points redemption, referral code | `MemberStoreService` | Initial fixtures + Signals | Built |
| **member-portal**| Member Profile | `/profile` | `libs/member/feature-profile/.../member-feature-profile.ts` | Contact info, pillow & dietary preferences, communication channels, consent flags | `MemberStoreService` | Initial fixtures + Signals | Built |
| **member-portal**| Member Payments | `/payments` | `libs/member/feature-payments/.../member-feature-payments.ts` | Saved payment methods (cards), invoice history, PDF invoice download | `MemberStoreService` | Initial fixtures + Signals | Built |
| **member-portal**| Saved Favorites | `/favorites` | `libs/member/feature-favorites/.../member-feature-favorites.ts` | Saved rooms, experiences, and comparison sets | `MemberStoreService` | Initial fixtures + Signals | Built |
| **member-portal**| Member Support | `/support` | `libs/member/feature-support/.../member-feature-support.ts` | Open support tickets, concierge thread conversation, submit new service request | `MemberStoreService` | Initial fixtures + Signals | Built |
| **admin-dashboard**| Hotel Overview | `/` | `libs/hotel-admin/feature-dashboard/.../hotel-admin-feature-dashboard.ts` | KPIs (RevPAR, ADR, occupancy, revenue), revenue timeline, activity feed, arrivals | `AdminDataService` | `mockBackend.getOverview()` | Built |
| **admin-dashboard**| Rooms & Floor Plan | `/rooms` | `libs/hotel-admin/feature-rooms/.../hotel-admin-feature-rooms.ts` | Room inventory grid, status toggles (Available, Occupied, Cleaning, Maintenance) | `AdminDataService` | `mockBackend.getRooms()`, `updateRoomStatus()` | Built |
| **admin-dashboard**| Reservations / Bookings | `/bookings` | `libs/hotel-admin/feature-reservations/.../hotel-admin-feature-reservations.ts` | Timeline view, table view, manual booking modal, guest check-in action | `AdminDataService` | `mockBackend.getBookings()`, `checkInBooking()` | Built |
| **admin-dashboard**| Kitchen Kanban & Bar | `/kitchen` | `libs/hotel-admin/feature-kitchen/.../hotel-admin-feature-kitchen.ts` | Orders kanban by station (kitchen, bar, grill), fire order, print receipt, dispatch | `AdminDataService` | `mockBackend.getKitchenOrders()`, `updateKitchenOrderStatus()` | Built |
| **admin-dashboard**| Dish & Menu Studio | `/menu` | `libs/hotel-admin/feature-menu/.../hotel-admin-feature-menu.ts` | Dish catalog, add dish modal, pricing, modifiers, Happy Hour & Combo promotions | `AdminDataService` | `mockBackend.getMenuItems()`, `createMenuItem()` | Built |
| **admin-dashboard**| Staff Roster & Shifts | `/staff` | `libs/hotel-admin/feature-staff/.../hotel-admin-feature-staff.ts` | Employee roster, shift scheduler, role assignments, clock-in attendance | `AdminDataService` | `mockBackend.getStaffRoster()`, `getStaffShifts()` | Built |
| **admin-dashboard**| Suppliers & POs | `/suppliers` | `libs/hotel-admin/feature-suppliers/.../hotel-admin-feature-suppliers.ts` | Supplier vendor directory, create purchase order modal, invoices due | `AdminDataService` | `mockBackend.getSuppliers()`, `createPurchaseOrder()` | Built |
| **admin-dashboard**| Inventory & Stock | `/inventory` | `libs/hotel-admin/feature-inventory/.../hotel-admin-feature-inventory.ts` | Ingredient stock items, reorder thresholds, inventory depletion logs | `AdminDataService` | `mockBackend.getInventory()`, `getInventoryDepletions()` | Built |
| **admin-dashboard**| Payments & POS Cashier | `/payments` | `libs/hotel-admin/feature-payments/.../hotel-admin-feature-payments.ts` | Transaction ledger, payment method mix (Card, M-Pesa, Cash), refund approvals | `AdminDataService` | `mockBackend.getTransactions()`, `approveRefund()` | Built |
| **admin-dashboard**| Guests & CRM | `/guests` | `libs/hotel-admin/feature-guests/.../hotel-admin-feature-guests.ts` | Guest CRM profiles, VIP tags, total stays, total spend, add guest modal | `AdminDataService` | `mockBackend.getGuests()`, `createGuest()` | Built |
| **admin-dashboard**| Reports & Audit | `/reports` | `libs/hotel-admin/feature-reports/.../hotel-admin-feature-reports.ts` | End of day report, item sales by server/waiter, sales by item, stock audit | `AdminDataService` | `mockBackend.getEndOfDayReport()`, `getServerSales()` | Built |
| **admin-dashboard**| Services Catalog | `/services` | `libs/hotel-admin/feature-services/.../hotel-admin-feature-services.ts` | Hotel services catalog, category filter, create service modal, publish toggle | `AdminDataService` | `mockBackend.getServices()`, `createService()` | Built |
| **admin-dashboard**| Brand & Venue Settings | `/settings` & `/settings/brand` | `libs/hotel-admin/feature-settings/.../hotel-admin-feature-settings.ts` | Wordmark, brand primary color, typography, policies, domain config, opening hours | `AdminDataService` | `mockBackend.getBrandSettings()`, `updateBrandSettings()` | Built |
| **platform-admin**| Tenants Control Plane | `/` | `libs/platform-admin/feature-tenants/.../platform-admin-feature-tenants.ts` | Super admin KPIs (24 active, MRR KES 1.26M, uptime 99.98%), tenant table, status transitions | `PlatformAdminDataService` | `mockBackend.getPlatformOverview()`, `getPlatformTenants()` | Built |
| **platform-admin**| Onboard Property | `/onboarding` | `libs/platform-admin/feature-onboarding/.../platform-admin-feature-onboarding.ts` | 4-step wizard: Property (hotels & dining-only), Brand, Plan & features, Go-live | `PlatformAdminDataService` | `mockBackend.saveOnboardingDraft()`, `provisionTenantFromOnboarding()` | Built |
| **platform-admin**| Subscriptions | `/subscriptions` | `libs/platform-admin/feature-subscriptions/.../platform-admin-feature-subscriptions.ts`| Tenant subscription contracts, renewal dates, MRR contribution | `PlatformAdminDataService` | `mockBackend.getPlatformTenants()` | Built |
| **platform-admin**| Billing & Invoices | `/billing` | `libs/platform-admin/feature-billing/.../platform-admin-feature-billing.ts` | Platform billing ledger, payment gateway payouts, overdue collections | `PlatformAdminDataService` | `mockBackend.getPlatformOverview()` | Built |
| **platform-admin**| Plans Catalog | `/plans` | `libs/platform-admin/feature-plans/.../platform-admin-feature-plans.ts` | Platform tiers: Starter (KES 18k), Growth (KES 38k), Luxury (KES 65k) | `PlatformAdminDataService` | `mockBackend.getPlatformPlans()` | Built |
| **platform-admin**| Usage Metrics | `/analytics` | `libs/platform-admin/feature-analytics/.../platform-admin-feature-analytics.ts`| Cross-tenant booking volume, API traffic, reservation growth, capacity usage | `PlatformAdminDataService` | `mockBackend.getPlatformOverview()` | Built |
| **platform-admin**| Feature Controls | `/features` | `libs/platform-admin/feature-system-settings/.../platform-admin-feature-system-settings.ts` | Per-tenant capability flags (AI Concierge, Dining, Loyalty, CRM, PosQuickBilling) | `PlatformAdminDataService` | `mockBackend.updateTenantFeatures()` | Built |
| **platform-admin**| Support Inbox | `/support` | `libs/platform-admin/feature-support/.../platform-admin-feature-support.ts` | Cross-tenant open support conversations, operator thread replies | `PlatformAdminDataService` | `mockBackend.getSupportConversations()` | Built |
| **platform-admin**| System Settings | `/system-settings` | `libs/platform-admin/feature-system-settings/.../platform-admin-feature-system-settings.ts` | Reserved subdomains, DNS apex domain, audit event logs | `PlatformAdminDataService` | `mockBackend.getPlatformOverview()` | Built |

---

## 3. Data-Access Libraries & Injection Tokens

1. **`libs/catalog/data-access`**:
   - `ROOMS_API = new InjectionToken<RoomsApi>('ROOMS_API')`
   - Abstract `RoomsApi` methods: `getRooms()`, `getRoomBySlug(slug)`, `searchRooms(query)`
   - `COMPARE_STORE`: Signal store tracking up to 3 rooms for comparison.
2. **`libs/booking/data-access`**:
   - `BOOKINGS_API = new InjectionToken<BookingsApi>('BOOKINGS_API')`
   - Abstract `BookingsApi` methods: `getBooking(reference)`, `createBooking(booking)`
   - `STAY_SEARCH_STORE`: Signal store tracking checkIn, checkOut, adults, children, rooms, stayRangeDisplay.
3. **`libs/dining/data-access`**:
   - `DINING_MENU_API = new InjectionToken<DiningMenuApi>('DINING_MENU_API')` (`getMenu()`)
   - `ORDERS_API = new InjectionToken<OrdersApi>('ORDERS_API')` (`getOrder(id)`, `createOrder(order)`)
   - `DINING_CART_STORE`: Signal store for guest dining cart, calculating items, subtotal, and fulfillment state.
4. **`libs/experiences/data-access`**:
   - `EXPERIENCES_API = new InjectionToken<ExperiencesApi>('EXPERIENCES_API')`
   - Abstract methods: `getExperiences()`, `getExperienceBySlug(slug)`
5. **`libs/payments/data-access`**:
   - `PAYMENTS_API = new InjectionToken<PaymentsApi>('PAYMENTS_API')`
   - Abstract methods: `applyPromo(code)`, `payOrder(request)`
6. **`libs/chatbot/data-access`**:
   - `CONCIERGE_API = new InjectionToken<ConciergeApi>('CONCIERGE_API')`
   - Abstract methods: `getTranscript()`, `getQuickActions()`, `reply(text)`
   - `CONCIERGE_STORE`: Signal store for message stream and typing indicator.
7. **`libs/member/data-access`**:
   - `MemberStoreService`: Signal store managing profile, bookings, orders, rewards, points history, invoices, payment methods, favorites, notifications, and support tickets.
8. **`libs/hotel-admin/data-access`**:
   - `AdminDataService`: Signal store backed by `mockBackend` exposing overview, rooms, bookings, timeline, kitchen orders, menu items, ingredients, transactions, guests, suppliers, inventory, shifts, roster, reports, end-of-day, server sales, inventory depletions, brand settings.
9. **`libs/platform-admin/data-access`**:
   - `PlatformAdminDataService`: Signal store backed by `mockBackend` exposing overview, tenants, plans, support conversations, and audit events.
10. **`libs/shared/auth`**:
    - `AuthService`: Authentication state, member login/register/forgot/reset/verify/mfa, staff login, session tokens, multi-tab `BroadcastChannel` synchronization.
    - `PlatformAuthService`: Platform owner authentication, permission verification, immutable audit log writer.

---

## 4. Realtime, File Uploads & External Integrations Discovery

### Realtime & Polling
- **Dining Order Tracking**: Polling / stream (`OrderStatus` transitions from `received` → `preparing` → `on-the-way` → `delivered`).
- **Kitchen Kanban**: Live station updates for kitchen, bar, grill orders when fired from POS or guest mobile site.
- **Cross-Tab Auth Sync**: `BroadcastChannel('getstarehe_auth_channel')` syncs sign-in and sign-out events across browser tabs.

### File Uploads & Downloads
- **Image Assets**: Room gallery images, hero imagery, menu item photos, brand logos, and service thumbnails.
- **ICS Calendar Invites**: Generated via `buildCalendarInvite()` for confirmed bookings.
- **POS / Guest Receipts**: Generated via `createOrPrintReceipt()` in `mockBackend` with thermal printer payload formatting.
- **PDF Export Jobs**: End-of-day audit summaries, server sales reports, invoices, and QR table code cards.

### External Integrations
- **Payment Providers**:
  - Safaricom M-Pesa (STK Push initiation + status query).
  - Credit/Debit Cards via PSP (Stripe/Checkout tokenized integration).
  - Room Charge ledger settlement.
- **Social OAuth Brokers**:
  - Google Identity Services.
  - Apple Sign In.
