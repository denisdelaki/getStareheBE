"""Tests verifying audience separation matrix and cross-tenant session hijacking protection."""

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from core.sessions.cookie_helpers import COOKIE_NAMES
from identity.models import User
from identity.services import create_session
from tenants.models import Domain, Tenant


@pytest.fixture
def client() -> APIClient:
    return APIClient()


@pytest.fixture
def hotel_tenant() -> Tenant:
    t = Tenant.objects.create(
        name="Hotel A", slug="hotel-a", business_type="hotel", status="active"
    )
    Domain.objects.create(
        tenant=t, host="hotela.getstarehe.com", kind="platform_subdomain", is_verified=True
    )
    return t


@pytest.fixture
def other_hotel_tenant() -> Tenant:
    t = Tenant.objects.create(
        name="Hotel B", slug="hotel-b", business_type="hotel", status="active"
    )
    Domain.objects.create(
        tenant=t, host="hotelb.getstarehe.com", kind="platform_subdomain", is_verified=True
    )
    return t


@pytest.mark.django_db
class TestAudienceIsolation:
    def test_member_cookie_cannot_authenticate_admin_session(
        self, client: APIClient, hotel_tenant: Tenant, rf: object
    ) -> None:
        user = User.objects.create_user(
            email="guest@example.com",
            password="Password123456!",
            audience="member",
            tenant=hotel_tenant,
        )
        from django.test import RequestFactory

        req = RequestFactory().get("/")
        session, raw_token, _ = create_session(user, audience="member", request=req)

        # Set member cookie on client
        client.cookies[COOKIE_NAMES["member"]] = raw_token

        # Attempt to access admin session endpoint
        admin_session_url = reverse("auth-admin-session")
        response = client.get(admin_session_url, HTTP_HOST="hotela.getstarehe.com")
        # Must be rejected as unauthenticated (admin expects __Host-adm_sid, not __Host-mbr_sid)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_admin_cookie_cannot_authenticate_member_session(
        self, client: APIClient, hotel_tenant: Tenant
    ) -> None:
        staff = User.objects.create_user(
            email="staff@example.com",
            password="Password123456!",
            audience="admin",
            tenant=hotel_tenant,
        )
        from django.test import RequestFactory

        req = RequestFactory().get("/")
        session, raw_token, _ = create_session(staff, audience="admin", request=req)

        # Set admin cookie
        client.cookies[COOKIE_NAMES["admin"]] = raw_token

        # Attempt to access member session endpoint
        member_session_url = reverse("auth-member-session")
        response = client.get(member_session_url, HTTP_HOST="hotela.getstarehe.com")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_tenant_mismatch_revokes_member_session(
        self, client: APIClient, hotel_tenant: Tenant, other_hotel_tenant: Tenant
    ) -> None:
        """A member session issued for Tenant A used on Tenant B's host is revoked immediately."""
        user = User.objects.create_user(
            email="guest.traveler@example.com",
            password="Password123456!",
            audience="member",
            tenant=hotel_tenant,
        )
        from django.test import RequestFactory

        req = RequestFactory().get("/")
        session, raw_token, _ = create_session(user, audience="member", request=req)

        # Traveler sends Tenant A cookie to Tenant B host
        client.cookies[COOKIE_NAMES["member"]] = raw_token
        url = reverse("auth-member-session")
        response = client.get(url, HTTP_HOST="hotelb.getstarehe.com")

        # Rejected with 403 TENANT_MISMATCH
        assert response.status_code == status.HTTP_403_FORBIDDEN

        # Session in database must have been revoked to prevent hijacking
        session.refresh_from_db()
        assert session.revoked_at is not None
        assert session.is_valid() is False
