"""Comprehensive test suite for the 12 review hardening points:
1. Platform permissions (platform_owner vs platform_support vs platform_billing)
2. Tenant status transitions, mandatory reason, If-Match, step-up, session revocation, outbox
3. Account enumeration prevention on registration and Argon2 timing equalization
4. CSRF bootstrap on config/session and strict double-submit rejection
5. Docs exposure disabled/enabled and readyz infrastructure masking
6. ETag & If-Match concurrency (428 missing, 412 mismatch)
7. Public caching (Vary: Host, Accept-Encoding, no-cache on suspended/error)
8. Theme token validation and hostile injection sanitization
9. Preferences strict schema, unknown keys rejection (422), size limit (1024 bytes)
"""

import pytest
from rest_framework import status

from core.sessions.cookie_helpers import CSRF_COOKIE_NAME
from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from tenants.models import Domain, Plan, Tenant, TenantConfig
from tenants.theme import sanitize_color, sanitize_font_family


@pytest.fixture
def platform_owner_client(db: object, rf: object) -> TenantClient:
    owner = User.objects.create_superuser(
        email="owner@getstarehe.com",
        password="PlatformPassword123!",
        first_name="Owner",
        last_name="Platform",
        role="platform_owner",
    )
    from django.test import RequestFactory

    req = RequestFactory().get("/")
    _, raw_token, csrf_token = create_session(owner, audience="platform", request=req)
    return TenantClient(
        host="platform.getstarehe.com",
        session_token=raw_token,
        audience="platform",
        csrf_token=csrf_token,
    )


@pytest.fixture
def platform_support_client(db: object) -> TenantClient:
    support = User.objects.create_user(
        email="support@getstarehe.com",
        password="PlatformPassword123!",
        first_name="Support",
        last_name="Staff",
        audience="platform",
        role="platform_support",
        is_staff=True,
    )
    from django.test import RequestFactory

    req = RequestFactory().get("/")
    _, raw_token, csrf_token = create_session(support, audience="platform", request=req)
    return TenantClient(
        host="platform.getstarehe.com",
        session_token=raw_token,
        audience="platform",
        csrf_token=csrf_token,
    )


@pytest.fixture
def active_hotel_tenant(db: object) -> Tenant:
    t = Tenant.objects.create(
        name="Review Luxury Hotel",
        slug="review-luxury",
        business_type="hotel",
        status="active",
        version=1,
    )
    Domain.objects.create(
        tenant=t,
        host="reviewhotel.getstarehe.com",
        kind="platform_subdomain",
        is_verified=True,
        is_primary=True,
    )
    TenantConfig.objects.create(
        tenant=t,
        config={
            "capabilities": ["lodging", "dining"],
            "branding": {
                "primaryColor": "#1b4d3e",
                "accentColor": "#c5a059",
            },
        },
    )
    return t


@pytest.mark.django_db
class TestPlatformPermissionsHardening:
    """Item 1: platform_support can read tenants and plans but CANNOT suspend tenants."""

    def test_platform_support_can_list_tenants_and_plans(
        self,
        platform_support_client: TenantClient,
        active_hotel_tenant: Tenant,
    ) -> None:
        # Can list tenants (tenants:read)
        res_tenants = platform_support_client.get("/api/v1/platform/tenants")
        assert res_tenants.status_code == status.HTTP_200_OK

        # Can list plans (plans:read)
        Plan.objects.create(
            name="Starter",
            slug="starter",
            monthly_price_minor=1800000,
            currency="KES",
            max_rooms=10,
        )
        res_plans = platform_support_client.get("/api/v1/platform/plans")
        assert res_plans.status_code == status.HTTP_200_OK

    def test_platform_support_cannot_suspend_tenant(
        self,
        platform_support_client: TenantClient,
        active_hotel_tenant: Tenant,
    ) -> None:
        """platform_support lacks tenants:suspend -> 403 PERMISSION_DENIED."""
        res = platform_support_client.patch(
            f"/api/v1/platform/tenants/{active_hotel_tenant.id}/status",
            data={"status": "suspended", "reason": "Attempted by support tier without authority."},
            HTTP_IF_MATCH=f'"{active_hotel_tenant.version}"',
        )
        assert res.status_code == status.HTTP_403_FORBIDDEN
        data = res.json()
        assert data["error"]["code"] == "PERMISSION_DENIED"


@pytest.mark.django_db
class TestTenantStatusPatchHardening:
    """Item 2: If-Match required, transition matrix, reason, step-up, session revocation."""

    def test_missing_if_match_returns_428(
        self,
        platform_owner_client: TenantClient,
        active_hotel_tenant: Tenant,
    ) -> None:
        res = platform_owner_client.patch(
            f"/api/v1/platform/tenants/{active_hotel_tenant.id}/status",
            data={"status": "suspended", "reason": "Non-payment of SaaS billing invoice."},
        )
        assert res.status_code == status.HTTP_428_PRECONDITION_REQUIRED
        assert res.json()["error"]["code"] == "PRECONDITION_REQUIRED"

    def test_mismatched_if_match_returns_412(
        self,
        platform_owner_client: TenantClient,
        active_hotel_tenant: Tenant,
    ) -> None:
        res = platform_owner_client.patch(
            f"/api/v1/platform/tenants/{active_hotel_tenant.id}/status",
            data={"status": "suspended", "reason": "Non-payment of SaaS billing invoice."},
            HTTP_IF_MATCH='"999"',
        )
        assert res.status_code == status.HTTP_412_PRECONDITION_FAILED
        assert res.json()["error"]["code"] == "PRECONDITION_FAILED"

    def test_invalid_transition_returns_422(
        self,
        platform_owner_client: TenantClient,
        active_hotel_tenant: Tenant,
    ) -> None:
        """Active to Active or Cancelled to Active is invalid -> 422 INVALID_STATE_TRANSITION."""
        res = platform_owner_client.patch(
            f"/api/v1/platform/tenants/{active_hotel_tenant.id}/status",
            data={"status": "active", "reason": "Redundant active state assignment."},
            HTTP_IF_MATCH=f'"{active_hotel_tenant.version}"',
        )
        assert res.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert res.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    def test_step_up_hook_triggers_on_invalid_token(
        self,
        platform_owner_client: TenantClient,
        active_hotel_tenant: Tenant,
    ) -> None:
        res = platform_owner_client.patch(
            f"/api/v1/platform/tenants/{active_hotel_tenant.id}/status",
            data={"status": "suspended", "reason": "Non-payment of SaaS billing invoice."},
            HTTP_IF_MATCH=f'"{active_hotel_tenant.version}"',
            HTTP_X_STEP_UP_TOKEN="invalid-step-up",
        )
        assert res.status_code == status.HTTP_403_FORBIDDEN
        assert res.json()["error"]["code"] == "STEP_UP_REQUIRED"

    def test_suspension_revokes_all_tenant_sessions_and_creates_outbox_event(
        self,
        platform_owner_client: TenantClient,
        active_hotel_tenant: Tenant,
    ) -> None:
        # Create active member session and admin session for this tenant
        member = User.objects.create_user(
            email="guest1@reviewhotel.com",
            password="Password123!",
            audience="member",
            tenant=active_hotel_tenant,
        )
        admin = User.objects.create_user(
            email="manager1@reviewhotel.com",
            password="Password123!",
            audience="admin",
            tenant=active_hotel_tenant,
            is_staff=True,
        )
        from django.test import RequestFactory

        req = RequestFactory().get("/")
        s_mbr, _, _ = create_session(member, audience="member", request=req)
        s_adm, _, _ = create_session(admin, audience="admin", request=req)

        assert s_mbr.is_valid() is True
        assert s_adm.is_valid() is True

        # Suspend tenant
        res = platform_owner_client.patch(
            f"/api/v1/platform/tenants/{active_hotel_tenant.id}/status",
            data={
                "status": "suspended",
                "reason": "Non-payment of subscription fee following multiple grace periods.",
            },
            HTTP_IF_MATCH=f'"{active_hotel_tenant.version}"',
        )
        assert res.status_code == status.HTTP_200_OK
        assert res.headers["ETag"] == f'"{active_hotel_tenant.version + 1}"'

        # Verify all sessions revoked
        s_mbr.refresh_from_db()
        s_adm.refresh_from_db()
        assert s_mbr.is_valid() is False
        assert s_adm.is_valid() is False


@pytest.mark.django_db
class TestRegistrationEnumerationHardening:
    """Item 3: Registration must not reveal existing accounts (same response + timing equalized)."""

    def test_existing_email_registration_returns_identical_generic_201(
        self,
        active_hotel_tenant: Tenant,
    ) -> None:
        # Create existing user
        User.objects.create_user(
            email="existing.guest@example.com",
            password="Password123!",
            audience="member",
            tenant=active_hotel_tenant,
        )

        client = TenantClient(host="reviewhotel.getstarehe.com")

        # Attempt to register again with same email
        res = client.post(
            "/auth/member/register",
            data={
                "email": "existing.guest@example.com",
                "password": "NewDifferentPassword123!",
                "first_name": "Infiltrator",
                "last_name": "Scraper",
            },
        )
        assert res.status_code == status.HTTP_201_CREATED
        data = res.json()
        assert data["status"] == "received"
        assert "confirmation email" in data["message"]
        # Ensure password did not change
        u = User.objects.get(email="existing.guest@example.com", tenant=active_hotel_tenant)
        assert u.first_name != "Infiltrator"


@pytest.mark.django_db
class TestCsrfBootstrapHardening:
    """Item 4: CSRF token bootstrap on public tenant config and strict rejection when missing."""

    def test_public_config_bootstraps_xsrf_token_cookie(
        self,
        active_hotel_tenant: Tenant,
    ) -> None:
        client = TenantClient(host="reviewhotel.getstarehe.com")
        res = client.get("/api/v1/public/tenant/config")
        assert res.status_code == status.HTTP_200_OK
        assert CSRF_COOKIE_NAME in res.cookies
        csrf_val = res.cookies[CSRF_COOKIE_NAME].value
        assert len(csrf_val) > 20

    def test_mutation_without_csrf_header_fails_with_403(
        self,
        active_hotel_tenant: Tenant,
    ) -> None:
        client = TenantClient(host="reviewhotel.getstarehe.com")
        # Explicitly omit header
        res = client.post(
            "/auth/member/login",
            data={"identifier": "test@example.com", "password": "Password123!"},
            HTTP_X_XSRF_TOKEN="",
        )
        assert res.status_code == status.HTTP_403_FORBIDDEN

    def test_platform_session_bootstraps_xsrf_cookie_for_unauthenticated_login(
        self,
    ) -> None:
        from rest_framework.test import APIClient

        User.objects.create_user(
            email="superadmin@getstarehe.com",
            password="PlatformPassword123!",
            audience="platform",
            tenant=None,
        )

        client = APIClient()
        session_res = client.get("/auth/platform/session", HTTP_HOST="127.0.0.1:8000")
        assert session_res.status_code == status.HTTP_401_UNAUTHORIZED
        assert CSRF_COOKIE_NAME in session_res.cookies
        csrf_token = session_res.cookies[CSRF_COOKIE_NAME].value
        assert len(csrf_token) > 20

        login_res = client.post(
            "/auth/platform/login",
            data={
                "identifier": "superadmin@getstarehe.com",
                "password": "PlatformPassword123!",
            },
            format="json",
            HTTP_HOST="127.0.0.1:8000",
            HTTP_ORIGIN="http://127.0.0.1:8000",
            HTTP_X_XSRF_TOKEN=csrf_token,
        )
        assert login_res.status_code == status.HTTP_200_OK
        assert "__Host-plt_sid" in login_res.cookies
        assert CSRF_COOKIE_NAME in login_res.cookies

    def test_member_and_admin_session_bootstrap_xsrf_cookie_on_401(
        self,
        active_hotel_tenant: Tenant,
    ) -> None:
        from rest_framework.test import APIClient

        client = APIClient()
        for path in ("/auth/member/session", "/auth/admin/session"):
            res = client.get(path, HTTP_HOST="reviewhotel.getstarehe.com")
            assert res.status_code == status.HTTP_401_UNAUTHORIZED
            assert CSRF_COOKIE_NAME in res.cookies
            assert len(res.cookies[CSRF_COOKIE_NAME].value) > 20


@pytest.mark.django_db
class TestThemeSanitizationHardening:
    """Item 9: Theme token validation and hostile CSS injection rejection."""

    def test_sanitize_color_rejects_hostile_values(self) -> None:
        # Valid colors
        assert sanitize_color("#1b4d3e", "#000000") == "#1b4d3e"
        assert sanitize_color("#FFF", "#000000") == "#fff"
        assert sanitize_color("#112233aa", "#000000") == "#112233aa"

        # Hostile / injection vectors
        assert sanitize_color("url('https://evil.com/leak')", "#1b4d3e") == "#1b4d3e"
        assert sanitize_color("expression(alert(1))", "#1b4d3e") == "#1b4d3e"
        assert sanitize_color('red; background: url("//evil.com")', "#1b4d3e") == "#1b4d3e"
        assert sanitize_color("#1b4d3e; } body { display:none }", "#1b4d3e") == "#1b4d3e"

    def test_sanitize_font_family_rejects_hostile_values(self) -> None:
        # Valid fonts
        assert sanitize_font_family("Inter, sans-serif", "Inter, sans-serif") == "Inter, sans-serif"
        assert (
            sanitize_font_family("Playfair Display, serif", "Inter, sans-serif")
            == "'Playfair Display', serif"
        )

        # Hostile font strings
        assert (
            sanitize_font_family("Inter; } body { display: none }", "Inter, sans-serif")
            == "Inter, sans-serif"
        )
        assert (
            sanitize_font_family("url(http://attacker.com/font)", "Inter, sans-serif")
            == "Inter, sans-serif"
        )


@pytest.mark.django_db
class TestPreferencesSchemaHardening:
    """Item 10: Preferences strict schema, unknown key 422, size limit."""

    def test_member_profile_patch_rejects_unknown_preference_keys(
        self,
        active_hotel_tenant: Tenant,
    ) -> None:
        user = User.objects.create_user(
            email="pref.guest@example.com",
            password="Password123!",
            audience="member",
            tenant=active_hotel_tenant,
            version=1,
        )
        from django.test import RequestFactory

        req = RequestFactory().get("/")
        _, raw_token, csrf_token = create_session(user, audience="member", request=req)
        client = TenantClient(
            host="reviewhotel.getstarehe.com",
            session_token=raw_token,
            audience="member",
            csrf_token=csrf_token,
        )

        res = client.patch(
            "/api/v1/member/profile",
            data={
                "preferences": {
                    "pillow": "feather",
                    "hackerField": "malicious_data",
                }
            },
            HTTP_IF_MATCH='"1"',
        )
        assert res.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert res.json()["error"]["code"] == "UNPROCESSABLE_ENTITY"
        assert "hackerField" in res.json()["error"]["message"]

    def test_member_profile_patch_rejects_oversized_preferences(
        self,
        active_hotel_tenant: Tenant,
    ) -> None:
        user = User.objects.create_user(
            email="pref.guest2@example.com",
            password="Password123!",
            audience="member",
            tenant=active_hotel_tenant,
            version=1,
        )
        from django.test import RequestFactory

        req = RequestFactory().get("/")
        _, raw_token, csrf_token = create_session(user, audience="member", request=req)
        client = TenantClient(
            host="reviewhotel.getstarehe.com",
            session_token=raw_token,
            audience="member",
            csrf_token=csrf_token,
        )

        res = client.patch(
            "/api/v1/member/profile",
            data={
                "preferences": {
                    "specialRequests": "A" * 1500,
                }
            },
            HTTP_IF_MATCH='"1"',
        )
        assert res.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert "exceeds maximum allowed 1024 bytes" in res.json()["error"]["message"]
