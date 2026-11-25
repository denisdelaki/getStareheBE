"""Unit and integration tests for Member, Admin, and Platform authentication flows."""

import pytest
from django.urls import reverse
from rest_framework import status

from core.sessions.cookie_helpers import COOKIE_NAMES, CSRF_COOKIE_NAME
from core.testing.client import TenantClient
from identity.models import Session, User
from tenants.models import Domain, Tenant


@pytest.fixture
def client() -> TenantClient:
    return TenantClient(host="starehe.getstarehe.com")


@pytest.fixture
def tenant_hotel() -> Tenant:
    tenant = Tenant.objects.create(
        name="Starehe Hotel",
        slug="starehe-hotel",
        business_type="hotel",
        status="active",
    )
    Domain.objects.create(
        tenant=tenant,
        host="starehe.getstarehe.com",
        kind="platform_subdomain",
        is_verified=True,
    )
    return tenant


@pytest.fixture
def tenant_restaurant() -> Tenant:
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
    return tenant


@pytest.mark.django_db
class TestAuthenticationFlows:
    def test_member_registration_and_cookies(
        self, client: TenantClient, tenant_hotel: Tenant
    ) -> None:
        url = reverse("auth-member-register")
        payload = {
            "first_name": "Amelia",
            "last_name": "Reed",
            "email": "amelia.reed@example.com",
            "phone": "+254700123456",
            "password": "SuperSecretPassword123!",
            "marketing_consent": False,
        }

        response = client.post(url, payload, format="json", HTTP_HOST="starehe.getstarehe.com")
        assert response.status_code == status.HTTP_201_CREATED

        # Validate generic response body (enumeration prevention)
        data = response.json()
        assert data["status"] == "received"
        assert "confirmation email" in data["message"]

        # Validate user was created in DB
        user = User.objects.get(email="amelia.reed@example.com", tenant=tenant_hotel)
        assert user.first_name == "Amelia"

        # Validate CSRF Cookie set
        csrf_cookie = response.cookies[CSRF_COOKIE_NAME]
        assert csrf_cookie.value != ""
        assert not csrf_cookie.get("httponly")  # Readable by JS
        assert csrf_cookie["secure"] is True
        assert csrf_cookie["path"] == "/"
        assert csrf_cookie["domain"] == ""

    def test_login_failure_equivalence_and_zero_enumeration(
        self, client: TenantClient, tenant_hotel: Tenant
    ) -> None:
        url = reverse("auth-member-login")

        # 1. Non-existent user
        resp1 = client.post(
            url,
            {"identifier": "nonexistent@example.com", "password": "WrongPassword123!"},
            format="json",
            HTTP_HOST="starehe.getstarehe.com",
        )
        assert resp1.status_code == status.HTTP_401_UNAUTHORIZED
        assert resp1.json()["error"]["code"] == "INVALID_CREDENTIALS"
        assert resp1.json()["error"]["message"] == "We couldn't sign you in with those details."

        # 2. Existing user with wrong password
        User.objects.create_user(
            email="existing@example.com",
            password="CorrectPassword123!",
            audience="member",
            tenant=tenant_hotel,
        )
        resp2 = client.post(
            url,
            {"identifier": "existing@example.com", "password": "WrongPassword123!"},
            format="json",
            HTTP_HOST="starehe.getstarehe.com",
        )
        assert resp2.status_code == status.HTTP_401_UNAUTHORIZED
        assert resp2.json()["error"]["code"] == "INVALID_CREDENTIALS"
        assert resp2.json()["error"]["message"] == "We couldn't sign you in with those details."

        # Both responses must be identical in structure
        assert resp1.json()["error"]["code"] == resp2.json()["error"]["code"]

    def test_cross_tenant_credential_isolation(
        self, client: TenantClient, tenant_hotel: Tenant, tenant_restaurant: Tenant
    ) -> None:
        # Same email registered in Hotel A and Restaurant B with different passwords
        email = "cross.tenant@example.com"
        User.objects.create_user(
            email=email,
            password="HotelPassword123!",
            audience="member",
            tenant=tenant_hotel,
        )
        User.objects.create_user(
            email=email,
            password="RestaurantPassword123!",
            audience="member",
            tenant=tenant_restaurant,
        )

        url = reverse("auth-member-login")

        # 1. Hotel password succeeds on Hotel host
        resp_hotel = client.post(
            url,
            {"identifier": email, "password": "HotelPassword123!"},
            format="json",
            HTTP_HOST="starehe.getstarehe.com",
        )
        assert resp_hotel.status_code == status.HTTP_200_OK

        # Update client CSRF cookie & header to the new token issued during login
        if CSRF_COOKIE_NAME in resp_hotel.cookies:
            client.csrf_token = resp_hotel.cookies[CSRF_COOKIE_NAME].value
            client.cookies[CSRF_COOKIE_NAME] = client.csrf_token

        # 2. Hotel password FAILS on Restaurant host (zero cross-tenant leak)
        resp_restaurant = client.post(
            url,
            {"identifier": email, "password": "HotelPassword123!"},
            format="json",
            HTTP_HOST="seaside.getstarehe.com",
        )
        assert resp_restaurant.status_code == status.HTTP_401_UNAUTHORIZED
        assert resp_restaurant.json()["error"]["code"] == "INVALID_CREDENTIALS"

        # 3. Restaurant password succeeds on Restaurant host
        resp_restaurant_ok = client.post(
            url,
            {"identifier": email, "password": "RestaurantPassword123!"},
            format="json",
            HTTP_HOST="seaside.getstarehe.com",
        )
        assert resp_restaurant_ok.status_code == status.HTTP_200_OK

    def test_member_logout_revokes_session_and_clears_cookies(
        self, client: TenantClient, tenant_hotel: Tenant
    ) -> None:
        user = User.objects.create_user(
            email="logout.user@example.com",
            password="Password123456!",
            audience="member",
            tenant=tenant_hotel,
        )

        # Login to obtain cookies
        login_url = reverse("auth-member-login")
        login_res = client.post(
            login_url,
            {"identifier": user.email, "password": "Password123456!"},
            format="json",
            HTTP_HOST="starehe.getstarehe.com",
        )
        raw_cookie = login_res.cookies[COOKIE_NAMES["member"]].value
        if CSRF_COOKIE_NAME in login_res.cookies:
            client.csrf_token = login_res.cookies[CSRF_COOKIE_NAME].value
            client.cookies[CSRF_COOKIE_NAME] = client.csrf_token

        # Logout
        logout_url = reverse("auth-member-logout")
        client.cookies[COOKIE_NAMES["member"]] = raw_cookie
        logout_res = client.post(logout_url, HTTP_HOST="starehe.getstarehe.com")
        assert logout_res.status_code == status.HTTP_204_NO_CONTENT

        # Session in DB must be revoked
        session = Session.objects.filter(user=user).first()
        assert session is not None
        assert session.revoked_at is not None
        assert session.is_valid() is False
