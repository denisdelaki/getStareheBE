# Frontend Integration & Handoff Guide

This guide provides the frontend engineering team (`public-site`, `member-portal`, `admin-dashboard`, `platform-admin`) with the exact technical specifications required to integrate seamlessly with the live backend without runtime surprises.

---

## 1. Authentication, Sessions & CSRF End-to-End Flow

The backend uses **audience-isolated, host-only HTTP cookies** and strict **Double-Submit Cookie CSRF** protection:

### A. Cookie Names & Isolation
- **Guest Members**: `__Host-mbr_sid` (HttpOnly, Secure, SameSite=Lax, Path=/)
- **Tenant Staff Admin**: `__Host-adm_sid` (HttpOnly, Secure, SameSite=Lax, Path=/)
- **Platform Superadmin**: `__Host-plt_sid` (HttpOnly, Secure, SameSite=Lax, Path=/)

> [!IMPORTANT]
> `__Host-` prefixed cookies can NEVER be overwritten across subdomains and cannot be read by JavaScript. The browser automatically attaches them to API requests. Do NOT attempt to read them via `document.cookie`.

### B. CSRF Protection Flow (`XSRF-TOKEN`)
1. **Bootstrap**: Before authentication, the Angular app calls `GET /api/v1/public/tenant/config` or `GET /auth/{audience}/session`.
2. The server responds with `Set-Cookie: XSRF-TOKEN=...; SameSite=Lax; Path=/` (readable by JavaScript).
3. **Request Attachment**: On every mutating request (`POST`, `PUT`, `PATCH`, `DELETE`), the Angular `HttpClientXsrfModule` must read the `XSRF-TOKEN` cookie and set the `X-XSRF-TOKEN` HTTP header.
4. **Failure Case**: Missing or mismatched header returns `403 FORBIDDEN` with code `CSRF_FAILED`.

### C. Session Expiration & Invalidation Codes
| HTTP Status | Machine Code | Cause | Recommended Angular Action |
|---|---|---|---|
| `401 Unauthorized` | `UNAUTHORIZED` | Missing, expired, or invalid session cookie | Redirect to `/login` and clear client-side user store |
| `401 Unauthorized` | `INVALID_CREDENTIALS` | Incorrect email or password during login | Display error toast 'Invalid email or password' |
| `403 Forbidden` | `TENANT_MISMATCH` | Session belongs to Tenant A but request arrived at Tenant B | Invalidate session, prompt user to re-login at current tenant |
| `403 Forbidden` | `CAPABILITY_DISABLED` | Feature disabled in property tenant configuration | Hide navigation link; redirect from route to dashboard |
| `403 Forbidden` | `PERMISSION_DENIED` | Staff member lacks required role permission | Display warning toast 'You lack administrative permissions' |
| `412 Precondition Failed` | `PRECONDITION_FAILED` | Outdated ETag in `If-Match` header | Show dialog: 'Record changed by another user. Reloading...' and refetch |
| `428 Precondition Required`| `PRECONDITION_REQUIRED` | Mutating request omitted mandatory `If-Match` | Bug in API client interceptor: ensure ETag is passed |
| `429 Too Many Requests` | `RATE_LIMITED` | Throttling limit exceeded (e.g. login attempts) | Disable submit button and start countdown timer from `Retry-After` |


## 2. Base URLs & Dev Proxy Requirements

All applications must use relative path routing (`/api/v1/...` and `/auth/...`). In development, the Angular `proxy.conf.json` must forward the `Host` header:

```json
{
  "/api": {
    "target": "http://127.0.0.1:8000",
    "secure": false,
    "changeOrigin": false,
    "headers": {
      "X-Forwarded-Host": "hotela.getstarehe.com"
    }
  },
  "/auth": {
    "target": "http://127.0.0.1:8000",
    "secure": false,
    "changeOrigin": false,
    "headers": {
      "X-Forwarded-Host": "hotela.getstarehe.com"
    }
  }
}
```

## 3. Data Representation Standards

- **Monetary Values**: All monetary values are represented as integer minor currency units (e.g. `2500000` = KES 25,000.00). Divide by 100 before rendering in templates.
- **Date Fields**: Calendar dates use ISO-8601 `YYYY-MM-DD` (e.g. `2026-11-25`).
- **Timestamps**: UTC ISO-8601 with timezone offset (e.g. `2026-11-25T13:12:00.000000Z`).
- **Phone Numbers**: E.164 formatted strings (e.g. `+254700123456`).

## 4. Standard Response & Error Envelopes

### A. Error Envelope (RFC-9457 Aligned)
```json
{
  "error": {
    "code": "PRECONDITION_FAILED",
    "message": "Resource version mismatch. Reload and retry.",
    "status": 412,
    "details": {}
  }
}
```

### B. Optimistic Concurrency Protocol (Worked Example)
1. Fetch resource: `GET /api/v1/member/profile`
2. Save the `ETag` response header (e.g. `"W/\"abcdef123456\""`).
3. Send mutation: `PATCH /api/v1/member/profile`
   - Header: `If-Match: "W/\"abcdef123456\""`
4. If another tab or user updated the profile, server aborts with `412 Precondition Failed`.

## 5. Mock API Divergence Report

The following differences exist between `tools/mock-api` and the real backend. Frontend developers must update `libs/shared/api-client` to target the real schemas:

1. **Casing**: Mock backend uses lowercase/snake_case in certain order models; real backend enforces strict camelCase (`orderNumber` -> `sequentialId`, `item_id` -> `itemId`).
2. **Money**: Mock backend returned raw floats (`250.00`); real backend returns integer cents (`25000`).
3. **Concurrency**: Mock backend allowed unversioned PATCH; real backend requires `If-Match` header on room status, bookings check-in, menu item updates, and profile preferences.

## 6. What's Not Available Yet (Deferred Features)

Screens that still depend on mock data until subsequent implementation phases:
- In-app Chatbot / AI Concierge stream
- Table floor plan graphical drag-and-drop designer
- Supplier purchase orders and ingredient stock replenishment
- Staff work shift roster and clock-in/clock-out
- Support ticket multi-turn message thread
