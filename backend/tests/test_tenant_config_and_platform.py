"""Tests for Public Tenant Config & Platform Foundations (Step 6)."""

import pytest
from django.core.management import call_command
from rest_framework import status

from core.testing.client import TenantClient
from identity.models import User
from tenants.models import Plan, Tenant


@pytest.mark.django_db
class TestPublicTenantConfigAndTheme:
    def test_public_tenant_config_success(
        self, tenant_client: TenantClient, hotel_tenant: Tenant
    ) -> None:
        """PUB-TEN-001 returns branding, capabilities, and fulfillment for the verified host."""
        response = tenant_client.get("/api/v1/public/tenant/config")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert data["id"] == str(hotel_tenant.id)
        assert data["name"] == "Serena Mountain Lodge"
        assert data["businessType"] == "hotel"
        assert data["capabilities"] == ["lodging", "dining", "loyalty"]
        assert data["fulfillment"]["dineIn"] is True
        assert data["fulfillment"]["roomService"] is True
        assert "branding" in data
        assert response.headers["Cache-Control"] == "public, max-age=300"

    def test_public_tenant_theme_success(
        self, tenant_client: TenantClient, hotel_tenant: Tenant
    ) -> None:
        """PUB-TEN-002 returns runtime CSS variables and color tokens."""
        response = tenant_client.get("/api/v1/public/tenant/theme")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert "primaryColor" in data
        assert "cssVariables" in data
        assert "--color-primary" in data["cssVariables"]
        assert response.headers["Cache-Control"] == "public, max-age=3600"


@pytest.mark.django_db
class TestPlatformTenantAdministration:
    def test_platform_tenants_directory(
        self,
        hotel_tenant: Tenant,
        dining_tenant: Tenant,
        platform_session: tuple[str, str],
    ) -> None:
        """PLT-TEN-001 lists all managed tenants for platform super-admin."""
        plt_token, csrf_token = platform_session
        client = TenantClient(
            host="platform.getstarehe.com",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        response = client.get("/api/v1/platform/tenants")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert "items" in data
        assert len(data["items"]) >= 2
        names = [item["name"] for item in data["items"]]
        assert "Serena Mountain Lodge" in names
        assert "Talisman Bistro" in names

    def test_platform_tenant_detail(
        self,
        hotel_tenant: Tenant,
        platform_session: tuple[str, str],
    ) -> None:
        """PLT-TEN-002 retrieves tenant details, domains, and contract."""
        plt_token, csrf_token = platform_session
        client = TenantClient(
            host="platform.getstarehe.com",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        response = client.get(f"/api/v1/platform/tenants/{hotel_tenant.id}")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert data["id"] == str(hotel_tenant.id)
        assert data["name"] == "Serena Mountain Lodge"
        assert len(data["domains"]) >= 1

    def test_platform_tenant_status_suspension(
        self,
        hotel_tenant: Tenant,
        platform_session: tuple[str, str],
    ) -> None:
        """PLT-TEN-003 suspends a tenant with mandatory audit reason."""
        plt_token, csrf_token = platform_session
        client = TenantClient(
            host="platform.getstarehe.com",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        response = client.patch(
            f"/api/v1/platform/tenants/{hotel_tenant.id}/status",
            data={
                "status": "suspended",
                "reason": "Non-payment of SaaS platform subscription invoice for 60 days.",
            },
            format="json",
            HTTP_IF_MATCH=f'"{hotel_tenant.version}"',
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert data["status"] == "suspended"
        assert "auditEventId" in data

        hotel_tenant.refresh_from_db()
        assert hotel_tenant.status == "suspended"

    def test_platform_plans_catalog(
        self,
        platform_session: tuple[str, str],
    ) -> None:
        """PLT-PLN-001 lists available subscription tiers."""
        Plan.objects.create(
            name="Starter",
            slug="starter-test",
            monthly_price_minor=500000,
            currency="KES",
            max_rooms=10,
            features=["lodging", "dining"],
        )

        plt_token, csrf_token = platform_session
        client = TenantClient(
            host="platform.getstarehe.com",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        response = client.get("/api/v1/platform/plans")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert len(data) >= 1
        assert data[0]["name"] == "Starter"
        assert data[0]["monthlyPriceMinor"] == 500000


@pytest.mark.django_db
class TestSeedDemoCommand:
    def test_seed_demo_executes_cleanly(self) -> None:
        """seed_demo populates demo tenants, plans, and accounts idempotently."""
        call_command("seed_demo")

        assert Tenant.objects.filter(slug="serena-mountain").exists()
        assert Tenant.objects.filter(slug="talisman-bistro").exists()
        assert Plan.objects.filter(slug="starter").exists()
        assert Plan.objects.filter(slug="growth").exists()
        assert Plan.objects.filter(slug="luxury").exists()
        assert User.objects.filter(email="superadmin@getstarehe.com").exists()
        assert User.objects.filter(email="manager@hotela.getstarehe.com").exists()

        # Idempotency: re-running does not duplicate
        call_command("seed_demo")
        assert Tenant.objects.filter(slug="serena-mountain").count() == 1
