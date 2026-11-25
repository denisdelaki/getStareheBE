"""Unit and integration tests for tenant resolution and middleware security."""

import pytest
from django.core.cache import cache
from django.test import RequestFactory, override_settings

from core.tenancy.context import get_active_tenant_id
from core.tenancy.middleware import TenantResolutionMiddleware
from tenants.models import Domain, Tenant


@pytest.fixture
def middleware() -> TenantResolutionMiddleware:
    def dummy_response(request):
        from django.http import HttpResponse

        return HttpResponse("OK")

    return TenantResolutionMiddleware(dummy_response)


@pytest.fixture
def rf() -> RequestFactory:
    return RequestFactory()


@pytest.mark.django_db
class TestTenantResolutionMiddleware:
    def setup_method(self) -> None:
        cache.clear()

    def test_custom_domain_resolution_success(
        self, middleware: TenantResolutionMiddleware, rf: RequestFactory
    ) -> None:
        tenant = Tenant.objects.create(
            name="Starehe House",
            slug="starehe-house",
            business_type="hotel",
            status="active",
        )
        Domain.objects.create(
            tenant=tenant,
            host="starehehouse.com",
            kind="custom",
            is_verified=True,
        )

        request = rf.get("/stay", HTTP_HOST="starehehouse.com")
        response = middleware(request)

        assert response.status_code == 200
        assert get_active_tenant_id() == str(tenant.id)
        assert getattr(request, "tenant_id", None) == str(tenant.id)

    def test_subdomain_resolution_success(
        self, middleware: TenantResolutionMiddleware, rf: RequestFactory
    ) -> None:
        tenant = Tenant.objects.create(
            name="Seaside Kitchen",
            slug="seaside-kitchen",
            business_type="dining_only",
            status="active",
        )
        Domain.objects.create(
            tenant=tenant,
            host="seaside.getstarehe.com",
            kind="platform_subdomain",
            is_verified=True,
        )

        request = rf.get("/dine", HTTP_HOST="seaside.getstarehe.com")
        response = middleware(request)

        assert response.status_code == 200
        assert get_active_tenant_id() == str(tenant.id)

    def test_unknown_host_returns_404(
        self, middleware: TenantResolutionMiddleware, rf: RequestFactory
    ) -> None:
        request = rf.get("/stay", HTTP_HOST="unknown-rogue-domain.com")
        response = middleware(request)

        assert response.status_code == 404
        assert b"NOT_FOUND" in response.content

    def test_suspended_tenant_rejected_on_all_endpoints_with_403(
        self, middleware: TenantResolutionMiddleware, rf: RequestFactory
    ) -> None:
        tenant = Tenant.objects.create(
            name="Suspended Lodge",
            slug="suspended-lodge",
            business_type="hotel",
            status="suspended",
        )
        Domain.objects.create(
            tenant=tenant,
            host="suspended.getstarehe.com",
            kind="platform_subdomain",
            is_verified=True,
        )

        # Suspended tenant is rejected on all endpoints including config with 403 TENANT_SUSPENDED
        request = rf.get("/api/v1/public/tenant/config", HTTP_HOST="suspended.getstarehe.com")
        response = middleware(request)

        assert response.status_code == 403
        assert b"TENANT_SUSPENDED" in response.content
        assert response.headers["Cache-Control"] == "no-cache, no-store, must-revalidate"

    def test_unverified_forwarded_host_spoofing_rejected(
        self, middleware: TenantResolutionMiddleware, rf: RequestFactory
    ) -> None:
        # Attacker sends Host: legit-domain.com with X-Forwarded-Host: victim-domain.com
        tenant = Tenant.objects.create(
            name="Legit Hotel",
            slug="legit-hotel",
            business_type="hotel",
            status="active",
        )
        Domain.objects.create(
            tenant=tenant,
            host="legit.getstarehe.com",
            kind="platform_subdomain",
            is_verified=True,
        )

        request = rf.get(
            "/stay",
            HTTP_HOST="legit.getstarehe.com",
            HTTP_X_FORWARDED_HOST="victim.getstarehe.com",
        )
        response = middleware(request)

        assert response.status_code == 200
        # Host header is honored, spoofed X-Forwarded-Host is ignored
        assert get_active_tenant_id() == str(tenant.id)

    @override_settings(
        TRUSTED_PROXY_SECRET="topsecretproof12345",  # noqa: S106
        TRUSTED_PROXY_HEADER="HTTP_X_PROXY_SECRET",
    )
    def test_verified_forwarded_host_accepted_with_proxy_secret(self, rf: RequestFactory) -> None:
        def dummy_response(request):
            from django.http import HttpResponse

            return HttpResponse("OK")

        middleware = TenantResolutionMiddleware(dummy_response)

        tenant = Tenant.objects.create(
            name="Vercel Tenant",
            slug="vercel-tenant",
            business_type="hotel",
            status="active",
        )
        Domain.objects.create(
            tenant=tenant,
            host="custom.hotel.com",
            kind="custom",
            is_verified=True,
        )

        # Behind Vercel rewrite with valid proof secret
        request = rf.get(
            "/stay",
            HTTP_HOST="internal-k8s.getstarehe.com",
            HTTP_X_FORWARDED_HOST="custom.hotel.com",
            HTTP_X_PROXY_SECRET="topsecretproof12345",  # noqa: S106
        )
        response = middleware(request)

        assert response.status_code == 200
        assert get_active_tenant_id() == str(tenant.id)
