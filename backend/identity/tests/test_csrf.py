"""Tests verifying dynamic multi-tenant double-submit CSRF enforcement."""

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from core.csrf.middleware import DynamicTenantCsrfMiddleware
from core.sessions.cookie_helpers import CSRF_COOKIE_NAME
from tenants.models import Domain, Tenant


@pytest.fixture
def csrf_middleware() -> DynamicTenantCsrfMiddleware:
    def dummy_view(request):
        return HttpResponse("SUCCESS")

    return DynamicTenantCsrfMiddleware(dummy_view)


@pytest.fixture
def rf() -> RequestFactory:
    return RequestFactory()


@pytest.fixture
def tenant() -> Tenant:
    t = Tenant.objects.create(
        name="CSRF Hotel", slug="csrf-hotel", business_type="hotel", status="active"
    )
    Domain.objects.create(
        tenant=t, host="csrf.getstarehe.com", kind="platform_subdomain", is_verified=True
    )
    return t


@pytest.mark.django_db
class TestDynamicTenantCsrf:
    def test_safe_methods_bypass_csrf(
        self, csrf_middleware: DynamicTenantCsrfMiddleware, rf: RequestFactory
    ) -> None:
        request = rf.get("/api/v1/member/profile")
        response = csrf_middleware(request)
        assert response.status_code == 200

    def test_mutating_request_without_csrf_header_fails_with_403(
        self, csrf_middleware: DynamicTenantCsrfMiddleware, rf: RequestFactory, tenant: Tenant
    ) -> None:
        request = rf.post("/api/v1/member/profile")
        request.tenant_id = str(tenant.id)  # type: ignore[attr-defined]
        request.COOKIES[CSRF_COOKIE_NAME] = "valid_csrf_token_123"
        # Missing X-XSRF-TOKEN header

        response = csrf_middleware(request)
        assert response.status_code == 403
        assert b"CSRF_FAILED" in response.content

    def test_mutating_request_with_token_mismatch_fails_with_403(
        self, csrf_middleware: DynamicTenantCsrfMiddleware, rf: RequestFactory, tenant: Tenant
    ) -> None:
        request = rf.post("/api/v1/member/profile", HTTP_X_XSRF_TOKEN="token_attacker")
        request.tenant_id = str(tenant.id)  # type: ignore[attr-defined]
        request.COOKIES[CSRF_COOKIE_NAME] = "token_legitimate"

        response = csrf_middleware(request)
        assert response.status_code == 403
        assert b"CSRF_FAILED" in response.content

    def test_mutating_request_with_untrusted_origin_fails_with_403(
        self, csrf_middleware: DynamicTenantCsrfMiddleware, rf: RequestFactory, tenant: Tenant
    ) -> None:
        token = "identical_token_123456"
        request = rf.post(
            "/api/v1/member/profile",
            HTTP_X_XSRF_TOKEN=token,
            HTTP_ORIGIN="https://evil-phishing-site.com",
            HTTP_HOST="csrf.getstarehe.com",
        )
        request.tenant_id = str(tenant.id)  # type: ignore[attr-defined]
        request.COOKIES[CSRF_COOKIE_NAME] = token

        response = csrf_middleware(request)
        assert response.status_code == 403
        assert b"CSRF_FAILED" in response.content
        assert b"Untrusted tenant origin" in response.content

    def test_mutating_request_with_valid_token_and_tenant_origin_succeeds(
        self, csrf_middleware: DynamicTenantCsrfMiddleware, rf: RequestFactory, tenant: Tenant
    ) -> None:
        token = "identical_token_123456"
        request = rf.post(
            "/api/v1/member/profile",
            HTTP_X_XSRF_TOKEN=token,
            HTTP_ORIGIN="https://csrf.getstarehe.com",
            HTTP_HOST="csrf.getstarehe.com",
        )
        request.tenant_id = str(tenant.id)  # type: ignore[attr-defined]
        request.COOKIES[CSRF_COOKIE_NAME] = token

        response = csrf_middleware(request)
        assert response.status_code == 200
        assert response.content == b"SUCCESS"
