"""Shared Pytest fixtures for multi-tenant isolation, audience authentication, and clients."""

import pytest
from django.test import RequestFactory

from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from tenants.models import Domain, Tenant, TenantConfig


@pytest.fixture
def rf() -> RequestFactory:
    return RequestFactory()


@pytest.fixture
def hotel_tenant(db: object) -> Tenant:
    t = Tenant.objects.create(
        name="Serena Mountain Lodge",
        slug="serena-mountain",
        business_type="hotel",
        status="active",
    )
    Domain.objects.create(
        tenant=t,
        host="hotela.getstarehe.com",
        kind="platform_subdomain",
        is_verified=True,
        is_primary=True,
    )
    TenantConfig.objects.create(
        tenant=t,
        config={
            "capabilities": ["lodging", "dining", "loyalty"],
            "fulfillment": {
                "dineIn": True,
                "roomService": True,
                "takeaway": False,
                "delivery": False,
            },
        },
    )
    return t


@pytest.fixture
def dining_tenant(db: object) -> Tenant:
    t = Tenant.objects.create(
        name="Talisman Bistro",
        slug="talisman-bistro",
        business_type="dining_only",
        status="active",
    )
    Domain.objects.create(
        tenant=t,
        host="dining.getstarehe.com",
        kind="platform_subdomain",
        is_verified=True,
        is_primary=True,
    )
    TenantConfig.objects.create(
        tenant=t,
        config={
            "capabilities": ["dining", "tableReservations", "qrTableOrdering"],
            "fulfillment": {
                "dineIn": True,
                "takeaway": True,
                "delivery": False,
                "roomService": False,
            },
        },
    )
    return t


@pytest.fixture
def other_tenant(db: object) -> Tenant:
    t = Tenant.objects.create(
        name="Sarova Stanley",
        slug="sarova-stanley",
        business_type="hotel",
        status="active",
    )
    Domain.objects.create(
        tenant=t,
        host="hotelb.getstarehe.com",
        kind="platform_subdomain",
        is_verified=True,
        is_primary=True,
    )
    TenantConfig.objects.create(
        tenant=t,
        config={
            "capabilities": ["lodging", "dining"],
            "fulfillment": {
                "dineIn": True,
                "roomService": False,
                "takeaway": False,
                "delivery": False,
            },
        },
    )
    return t


@pytest.fixture
def member_user(db: object, hotel_tenant: Tenant) -> User:
    return User.objects.create_user(
        email="guest.traveler@example.com",
        password="ValidPassword1234!",
        first_name="Wanjiku",
        last_name="Kamau",
        audience="member",
        tenant=hotel_tenant,
    )


@pytest.fixture
def member_session(db: object, member_user: User, rf: RequestFactory) -> tuple[str, str]:
    req = rf.get("/")
    session, raw_token, csrf_token = create_session(member_user, audience="member", request=req)
    return raw_token, csrf_token


@pytest.fixture
def admin_user(db: object, hotel_tenant: Tenant) -> User:
    return User.objects.create_user(
        email="manager@hotela.getstarehe.com",
        password="StaffPassword123!",
        first_name="Juma",
        last_name="Otieno",
        audience="admin",
        tenant=hotel_tenant,
        is_staff=True,
    )


@pytest.fixture
def admin_session(db: object, admin_user: User, rf: RequestFactory) -> tuple[str, str]:
    req = rf.get("/")
    session, raw_token, csrf_token = create_session(admin_user, audience="admin", request=req)
    return raw_token, csrf_token


@pytest.fixture
def platform_user(db: object) -> User:
    return User.objects.create_superuser(
        email="superadmin@getstarehe.com",
        password="PlatformSuperPassword123!",
        first_name="Super",
        last_name="Admin",
        role="platform_owner",
    )


@pytest.fixture
def platform_session(db: object, platform_user: User, rf: RequestFactory) -> tuple[str, str]:
    req = rf.get("/")
    session, raw_token, csrf_token = create_session(platform_user, audience="platform", request=req)
    return raw_token, csrf_token


@pytest.fixture
def tenant_client(hotel_tenant: Tenant) -> TenantClient:
    return TenantClient(host="hotela.getstarehe.com")


@pytest.fixture
def authenticated_member_client(
    hotel_tenant: Tenant, member_session: tuple[str, str]
) -> TenantClient:
    raw_token, csrf_token = member_session
    return TenantClient(
        host="hotela.getstarehe.com",
        session_token=raw_token,
        audience="member",
        csrf_token=csrf_token,
    )


@pytest.fixture
def authenticated_admin_client(
    hotel_tenant: Tenant, admin_session: tuple[str, str]
) -> TenantClient:
    raw_token, csrf_token = admin_session
    return TenantClient(
        host="hotela.getstarehe.com",
        session_token=raw_token,
        audience="admin",
        csrf_token=csrf_token,
    )
