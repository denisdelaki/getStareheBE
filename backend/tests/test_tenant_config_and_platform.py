"""Tests for Public Tenant Config & Platform Foundations (Step 6)."""

import pytest
from django.core.management import call_command
from django.test import override_settings
from rest_framework import status

from core.testing.client import TenantClient
from identity.models import User
from tenants.models import Domain, Plan, Tenant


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

    @override_settings(
        TENANT_DEV_DOMAIN_ENABLED=True,
        TENANT_DEV_BASE_DOMAIN="localhost",
        TENANT_DEV_PORT=4200,
        TENANT_DEV_SCHEME="http",
        ALLOW_DEV_ORIGIN_TENANT_FALLBACK=True,
    )
    def test_platform_create_tenant_persists_and_routes_via_localhost_4200(
        self,
        platform_session: tuple[str, str],
    ) -> None:
        """POST /api/v1/platform/tenants creates tenant + localhost:4200 dev link that routes."""
        Plan.objects.create(
            name="Growth",
            slug="growth",
            monthly_price_minor=3800000,
            currency="KES",
            max_rooms=50,
            features=["lodging", "dining"],
        )

        plt_token, csrf_token = platform_session
        client = TenantClient(
            host="127.0.0.1:8000",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        create_res = client.post(
            "/api/v1/platform/tenants",
            data={
                "name": "Savanna Bush Lodge",
                "subdomain": "savanna-bush",
                "propertyType": "Boutique hotel",
                "country": "Kenya",
                "roomsCount": 24,
                "plan": "Growth",
                "ownerEmail": "owner@savannabush.co.ke",
            },
            format="json",
        )
        assert create_res.status_code == status.HTTP_201_CREATED
        created = create_res.data
        assert created["name"] == "Savanna Bush Lodge"
        assert created["slug"] == "savanna-bush"
        assert created["subdomain"] == "savanna-bush.localhost:4200"
        assert created["url"] == "http://savanna-bush.localhost:4200"
        assert created["publicUrl"] == "http://savanna-bush.localhost:4200"
        assert created["plan"] == "Growth"
        assert created["priceDisplay"] == "KES 38,000/mo"
        assert created["roomsCount"] == 24

        # Verify persisted in DB with both dev and prod domains
        tenant = Tenant.objects.get(slug="savanna-bush")
        assert Domain.objects.filter(
            tenant=tenant, host="savanna-bush.localhost", is_verified=True
        ).exists()
        assert Domain.objects.filter(
            tenant=tenant, host="savanna-bush.getstarehe.com", is_verified=True
        ).exists()

        # Verify clicking http://savanna-bush.localhost:4200 routes to this exact tenant
        public_client = TenantClient(host="savanna-bush.localhost:4200")
        cfg_res = public_client.get("/api/v1/public/tenant/config")
        assert cfg_res.status_code == status.HTTP_200_OK
        assert cfg_res.data["id"] == str(tenant.id)
        assert cfg_res.data["name"] == "Savanna Bush Lodge"

        # Verify direct cross-origin call from http://savanna-bush.localhost:4200 -> 127.0.0.1:8000
        direct_client = TenantClient(host="127.0.0.1:8000")
        direct_res = direct_client.get(
            "/api/v1/public/tenant/config",
            HTTP_ORIGIN="http://savanna-bush.localhost:4200",
        )
        assert direct_res.status_code == status.HTTP_200_OK
        assert direct_res.data["id"] == str(tenant.id)

        # Duplicate subdomain returns 409 Conflict
        dup_res = client.post(
            "/api/v1/platform/tenants",
            data={"name": "Another Savanna", "subdomain": "savanna-bush"},
            format="json",
        )
        assert dup_res.status_code == status.HTTP_409_CONFLICT

    def test_platform_create_dining_only_tenant_and_rbac(
        self,
        platform_session: tuple[str, str],
    ) -> None:
        """Dining-only tenant creation enforces invariants and requires tenants:write."""
        from django.test import RequestFactory

        from identity.services import create_session

        plt_token, csrf_token = platform_session
        owner_client = TenantClient(
            host="platform.getstarehe.com",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        res = owner_client.post(
            "/api/v1/platform/tenants",
            data={
                "name": "Coastal Tapas Bar",
                "subdomain": "coastal-tapas",
                "propertyType": "Restaurant & Bar",
                "features": ["Dining", "QR Table Ordering"],
            },
            format="json",
        )
        assert res.status_code == status.HTTP_201_CREATED
        assert res.data["isDiningOnly"] is True
        assert "dining" in res.data["features"]
        assert "lodging" not in res.data["features"]
        assert res.data["url"] == "https://coastal-tapas.getstarehe.com"

        # Platform support user (lacks tenants:write) must be denied with 403
        support_user = User.objects.create_user(
            email="support.create@getstarehe.com",
            password="SupportPassword123!",
            audience="platform",
            role="platform_support",
            tenant=None,
        )
        req = RequestFactory().get("/")
        _, sup_token, sup_csrf = create_session(support_user, audience="platform", request=req)
        support_client = TenantClient(
            host="platform.getstarehe.com",
            session_token=sup_token,
            audience="platform",
            csrf_token=sup_csrf,
        )
        forbidden_res = support_client.post(
            "/api/v1/platform/tenants",
            data={"name": "Unauthorized Hotel", "subdomain": "unauth-hotel"},
            format="json",
        )
        assert forbidden_res.status_code == status.HTTP_403_FORBIDDEN

    @override_settings(
        TENANT_ID_ROUTING_ENABLED=True,
        TENANT_PATH_PREFIX="/t",
        SHARED_TENANT_HOSTS=["localhost", "127.0.0.1"],
        TENANT_DEV_PUBLIC_BASE_URL="http://localhost:4200",
        TENANT_DEV_MEMBER_BASE_URL="http://localhost:4201",
        TENANT_DEV_ADMIN_BASE_URL="http://localhost:4202",
    )
    def test_tenant_id_path_routing_across_public_member_and_admin_apps(
        self,
        platform_session: tuple[str, str],
        hotel_tenant: Tenant,
    ) -> None:
        """
        Onboarded tenant exposes /t/<tenantId> links for 4200/4201/4202, and backend
        resolves requests by X-Tenant-Id, Referer /t/<tenantId>/..., or /t/<tenantId>/api/...
        """
        plt_token, csrf_token = platform_session
        platform_client = TenantClient(
            host="127.0.0.1:8000",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        # 1. Onboard a new tenant and verify all three per-app /t/<tenantId> links
        create_res = platform_client.post(
            "/api/v1/platform/tenants",
            data={
                "name": "Kilifi Cove Resort",
                "subdomain": "kilifi-cove",
                "propertyType": "Boutique hotel",
                "country": "Kenya",
            },
            format="json",
        )
        assert create_res.status_code == status.HTTP_201_CREATED
        tid = str(create_res.data["id"])
        assert create_res.data["url"] == f"http://localhost:4200/t/{tid}"
        assert create_res.data["publicUrl"] == f"http://localhost:4200/t/{tid}"
        assert create_res.data["memberUrl"] == f"http://localhost:4201/t/{tid}"
        assert create_res.data["adminUrl"] == f"http://localhost:4202/t/{tid}"
        assert create_res.data["links"] == {
            "public": f"http://localhost:4200/t/{tid}",
            "member": f"http://localhost:4201/t/{tid}",
            "admin": f"http://localhost:4202/t/{tid}",
        }

        new_tenant = Tenant.objects.get(id=tid)

        # 2. Public-site (4200): resolve via X-Tenant-Id, Referer /t/<id>/..., and /t/<id>/api/...
        pub_client = TenantClient(host="localhost:4200")
        res_header = pub_client.get(
            "/api/v1/public/tenant/config",
            HTTP_X_TENANT_ID=tid,
        )
        assert res_header.status_code == status.HTTP_200_OK
        assert res_header.data["id"] == tid
        assert res_header.data["urls"]["admin"] == f"http://localhost:4202/t/{tid}"

        res_referer = pub_client.get(
            "/api/v1/public/tenant/config",
            HTTP_REFERER=f"http://localhost:4200/t/{tid}/stay",
        )
        assert res_referer.status_code == status.HTTP_200_OK
        assert res_referer.data["id"] == tid

        res_path = pub_client.get(f"/t/{tid}/api/v1/public/tenant/config")
        assert res_path.status_code == status.HTTP_200_OK
        assert res_path.data["id"] == tid

        # 3. Member-portal (4201): login + session with /t/<id> + shared-host CSRF Origin
        User.objects.create_user(
            email="guest@kilificove.co.ke",
            password="MemberPassword123!",
            audience="member",
            tenant=new_tenant,
        )
        member_client = TenantClient(host="localhost:4201")
        mbr_login = member_client.post(
            "/auth/member/login",
            data={"identifier": "guest@kilificove.co.ke", "password": "MemberPassword123!"},
            format="json",
            HTTP_X_TENANT_ID=tid,
            HTTP_ORIGIN="http://localhost:4201",
        )
        assert mbr_login.status_code == status.HTTP_200_OK
        assert str(mbr_login.data["user"]["tenant_id"]) == tid

        # 4. Admin-dashboard (4202): login + tenant-scoped API + cross-tenant isolation
        User.objects.create_user(
            email="admin@kilificove.co.ke",
            password="AdminPassword123!",
            audience="admin",
            role="admin",
            is_staff=True,
            tenant=new_tenant,
        )
        admin_client = TenantClient(host="localhost:4202")
        adm_login = admin_client.post(
            "/auth/admin/login",
            data={"identifier": "admin@kilificove.co.ke", "password": "AdminPassword123!"},
            format="json",
            HTTP_REFERER=f"http://localhost:4202/t/{tid}/services",
            HTTP_ORIGIN="http://localhost:4202",
        )
        assert adm_login.status_code == status.HTTP_200_OK
        assert str(adm_login.data["user"]["tenant_id"]) == tid

        adm_rooms = admin_client.get(
            "/api/v1/admin/rooms/types",
            HTTP_X_TENANT_ID=tid,
        )
        assert adm_rooms.status_code == status.HTTP_200_OK

        # Admin session for new_tenant cannot access another tenant's /t/<other_id>
        cross_tenant_res = admin_client.get(
            "/api/v1/admin/rooms/types",
            HTTP_X_TENANT_ID=str(hotel_tenant.id),
        )
        assert cross_tenant_res.status_code == status.HTTP_403_FORBIDDEN

        # Unknown tenantId returns 404
        missing_res = pub_client.get(
            "/api/v1/public/tenant/config",
            HTTP_X_TENANT_ID="00000000-0000-0000-0000-000000000000",
        )
        assert missing_res.status_code == status.HTTP_404_NOT_FOUND

    @override_settings(
        TENANT_ID_ROUTING_ENABLED=True,
        TENANT_PATH_PREFIX="/t",
        SHARED_TENANT_HOSTS=["localhost", "127.0.0.1"],
        TENANT_DEV_PUBLIC_BASE_URL="http://localhost:4200",
        TENANT_DEV_MEMBER_BASE_URL="http://localhost:4201",
        TENANT_DEV_ADMIN_BASE_URL="http://localhost:4202",
    )
    def test_onboarding_autogenerates_tenant_id_and_ignores_client_supplied_id(
        self,
        platform_session: tuple[str, str],
    ) -> None:
        """Onboarding always autogenerates tenantId (UUID) and unique slug when omitted."""
        plt_token, csrf_token = platform_session
        platform_client = TenantClient(
            host="127.0.0.1:8000",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        spoofed_id = "11111111-1111-1111-1111-111111111111"
        first = platform_client.post(
            "/api/v1/platform/tenants",
            data={"name": "Mombasa Palms", "id": spoofed_id, "tenantId": spoofed_id},
            format="json",
        )
        assert first.status_code == status.HTTP_201_CREATED
        generated_id_1 = str(first.data["id"])
        assert generated_id_1 != spoofed_id
        assert str(first.data["tenantId"]) == generated_id_1
        assert first.data["publicUrl"] == f"http://localhost:4200/t/{generated_id_1}"
        assert first.data["memberUrl"] == f"http://localhost:4201/t/{generated_id_1}"
        assert first.data["adminUrl"] == f"http://localhost:4202/t/{generated_id_1}"

        # Creating another tenant with the same name (case-insensitive) must fail with 409 Conflict
        duplicate_name = platform_client.post(
            "/api/v1/platform/tenants",
            data={"name": "mombasa palms", "subdomain": "different-slug"},
            format="json",
        )
        assert duplicate_name.status_code == status.HTTP_409_CONFLICT

        # Creating a tenant with a distinct name and no subdomain succeeds with a fresh ID
        second = platform_client.post(
            "/api/v1/platform/tenants",
            data={"name": "Diani Palms"},
            format="json",
        )
        assert second.status_code == status.HTTP_201_CREATED
        generated_id_2 = str(second.data["id"])
        assert generated_id_2 != generated_id_1
        assert second.data["slug"] != first.data["slug"]

    @override_settings(
        TENANT_ID_ROUTING_ENABLED=True,
        SHARED_TENANT_HOSTS=["localhost", "127.0.0.1"],
    )
    def test_tenant_admin_and_employee_credentials_lifecycle(
        self,
        platform_session: tuple[str, str],
        hotel_tenant: Tenant,
    ) -> None:
        """
        Verifies:
        1. Tenant creation autogenerates 1-hour admin credentials forcing password change.
        2. Expired temp password (>1h) is rejected with TEMP_PASSWORD_EXPIRED.
        3. Platform superadmin can reset tenant admin password.
        4. Tenant admin logs in, must change password, and completes password change.
        5. Tenant admin can create employees and reset employee passwords (strictly tenant-scoped).
        """
        from datetime import UTC, datetime, timedelta

        plt_token, csrf_token = platform_session
        platform_client = TenantClient(
            host="127.0.0.1:8000",
            session_token=plt_token,
            audience="platform",
            csrf_token=csrf_token,
        )

        # 1. Create tenant -> returns autogenerated 1-hour admin credentials
        create_res = platform_client.post(
            "/api/v1/platform/tenants",
            data={
                "name": "Lamu Coral Villa",
                "subdomain": "lamu-coral",
                "ownerEmail": "owner@lamucoral.co.ke",
            },
            format="json",
        )
        assert create_res.status_code == status.HTTP_201_CREATED
        tid = str(create_res.data["id"])
        creds = create_res.data["adminCredentials"]
        assert creds["email"] == "owner@lamucoral.co.ke"
        assert len(creds["temporaryPassword"]) >= 14
        assert creds["mustChangePassword"] is True
        assert creds["expiresAt"]

        admin_user = User.objects.get(id=creds["userId"])
        assert admin_user.must_change_password is True
        assert admin_user.temp_password_expires_at is not None

        # 2. Simulate > 1 hour elapsed without login -> rejected with TEMP_PASSWORD_EXPIRED
        admin_user.temp_password_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        admin_user.save(update_fields=["temp_password_expires_at"])

        adm_client = TenantClient(host="localhost:4202")
        expired_login = adm_client.post(
            f"/auth/admin/login?tenantId={tid}",
            data={
                "identifier": creds["email"],
                "password": creds["temporaryPassword"],
            },
            format="json",
            HTTP_ORIGIN="http://localhost:4202",
        )
        assert expired_login.status_code == status.HTTP_401_UNAUTHORIZED
        assert expired_login.data["error"]["code"] == "TEMP_PASSWORD_EXPIRED"

        # 3. Platform superadmin resets tenant admin password -> fresh 1-hour temp password
        reset_res = platform_client.post(
            f"/api/v1/platform/tenants/{tid}/admin-credentials/reset",
            data={"reason": "Initial temp password expired before first login"},
            format="json",
        )
        assert reset_res.status_code == status.HTTP_200_OK
        new_creds = reset_res.data["adminCredentials"]
        assert new_creds["temporaryPassword"] != creds["temporaryPassword"]
        assert new_creds["mustChangePassword"] is True

        # 4. Tenant admin logs in before expiry -> mustChangePassword=True -> changes password
        login_res = adm_client.post(
            f"/auth/admin/login?tenantId={tid}",
            data={
                "identifier": new_creds["email"],
                "password": new_creds["temporaryPassword"],
            },
            format="json",
            HTTP_ORIGIN="http://localhost:4202",
        )
        assert login_res.status_code == status.HTTP_200_OK
        assert login_res.data["user"]["mustChangePassword"] is True
        adm_client.set_session(login_res.cookies["__Host-adm_sid"].value, audience="admin")
        adm_client.csrf_token = login_res.cookies["XSRF-TOKEN"].value
        adm_client.cookies["XSRF-TOKEN"] = adm_client.csrf_token

        change_res = adm_client.post(
            f"/auth/admin/change-password?tenantId={tid}",
            data={
                "currentPassword": new_creds["temporaryPassword"],
                "newPassword": "MyStrongNewPassword2026!",
            },
            format="json",
            HTTP_ORIGIN="http://localhost:4202",
        )
        assert change_res.status_code == status.HTTP_200_OK
        assert change_res.data["user"]["mustChangePassword"] is False

        admin_user.refresh_from_db()
        assert admin_user.must_change_password is False
        assert admin_user.temp_password_expires_at is None

        # 5. Tenant admin creates an employee -> autogenerated 1-hour credentials
        emp_res = adm_client.post(
            f"/api/v1/admin/staff?tenantId={tid}",
            data={
                "firstName": "Amina",
                "lastName": "Hassan",
                "email": "amina@lamucoral.co.ke",
                "role": "reception",
            },
            format="json",
            HTTP_ORIGIN="http://localhost:4202",
        )
        assert emp_res.status_code == status.HTTP_201_CREATED
        emp_id = emp_res.data["employee"]["id"]
        emp_creds = emp_res.data["credentials"]
        assert emp_creds["email"] == "amina@lamucoral.co.ke"
        assert emp_creds["mustChangePassword"] is True

        # List staff returns both admin and new employee
        list_res = adm_client.get(f"/api/v1/admin/staff?tenantId={tid}")
        assert list_res.status_code == status.HTTP_200_OK
        emails = {item["email"] for item in list_res.data["items"]}
        assert "amina@lamucoral.co.ke" in emails

        # Tenant admin resets employee password
        emp_reset = adm_client.post(
            f"/api/v1/admin/staff/{emp_id}/reset-password?tenantId={tid}",
            data={"reason": "Employee forgot password"},
            format="json",
            HTTP_ORIGIN="http://localhost:4202",
        )
        assert emp_reset.status_code == status.HTTP_200_OK
        assert emp_reset.data["credentials"]["temporaryPassword"] != emp_creds["temporaryPassword"]

        # Cross-tenant isolation: cannot reset employee from another tenant
        other_emp = User.objects.create_user(
            email="other.staff@hotela.getstarehe.com",
            password="OtherPassword123!",
            audience="admin",
            role="staff",
            is_staff=True,
            tenant=hotel_tenant,
        )
        cross_reset = adm_client.post(
            f"/api/v1/admin/staff/{other_emp.id}/reset-password?tenantId={tid}",
            data={},
            format="json",
            HTTP_ORIGIN="http://localhost:4202",
        )
        assert cross_reset.status_code == status.HTTP_404_NOT_FOUND

    @override_settings(
        TENANT_ID_ROUTING_ENABLED=True,
        SHARED_TENANT_HOSTS=["localhost", "127.0.0.1"],
    )
    def test_api_query_param_tenant_id_isolates_tenant_data(
        self,
        hotel_tenant: Tenant,
        dining_tenant: Tenant,
    ) -> None:
        """Passing ?tenantId=<id> on API endpoints fetches data strictly for that tenant."""
        from catalog.models import RoomType

        RoomType.unscoped.create(
            tenant_id=hotel_tenant.id,
            slug="serena-suite",
            name="Serena Exclusive Suite",
            description="Only belongs to hotel_tenant",
            base_occupancy=2,
            max_occupancy=3,
            base_price_minor=2000000,
            currency="KES",
            is_published=True,
        )

        client = TenantClient(host="localhost:4200")

        # 1. Config via ?tenantId= returns each tenant's exact details
        cfg_hotel = client.get(f"/api/v1/public/tenant/config?tenantId={hotel_tenant.id}")
        assert cfg_hotel.status_code == status.HTTP_200_OK
        assert cfg_hotel.data["id"] == str(hotel_tenant.id)
        assert cfg_hotel.data["name"] == hotel_tenant.name

        cfg_dining = client.get(f"/api/v1/public/tenant/config?tenantId={dining_tenant.id}")
        assert cfg_dining.status_code == status.HTTP_200_OK
        assert cfg_dining.data["id"] == str(dining_tenant.id)
        assert cfg_dining.data["name"] == dining_tenant.name

        # 2. Rooms via ?tenantId= returns only hotel_tenant's rooms (403 for dining_only)
        rooms_hotel = client.get(f"/api/v1/public/rooms?tenantId={hotel_tenant.id}")
        assert rooms_hotel.status_code == status.HTTP_200_OK
        slugs = [r["slug"] for r in rooms_hotel.data["items"]]
        assert slugs == ["serena-suite"]

        rooms_dining = client.get(f"/api/v1/public/rooms?tenantId={dining_tenant.id}")
        assert rooms_dining.status_code == status.HTTP_403_FORBIDDEN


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
