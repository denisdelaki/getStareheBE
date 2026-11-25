"""Tests verifying rate-limiting and lockout on authentication attempts."""

import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status

from core.testing.client import TenantClient
from tenants.models import Domain, Tenant


@pytest.fixture
def client() -> TenantClient:
    return TenantClient(host="ratelimit.getstarehe.com")


@pytest.fixture
def tenant() -> Tenant:
    t = Tenant.objects.create(
        name="Rate Limit Hotel", slug="rate-limit-hotel", business_type="hotel", status="active"
    )
    Domain.objects.create(
        tenant=t, host="ratelimit.getstarehe.com", kind="platform_subdomain", is_verified=True
    )
    return t


@pytest.mark.django_db
class TestRateLimiting:
    def setup_method(self) -> None:
        cache.clear()

    def test_repeated_failed_attempts_trigger_rate_limit_lockout(
        self, client: TenantClient, tenant: Tenant
    ) -> None:
        url = reverse("auth-member-login")
        host = "ratelimit.getstarehe.com"
        payload = {"identifier": "target@example.com", "password": "WrongPassword!"}

        # 5 consecutive failed attempts
        for _ in range(5):
            resp = client.post(url, payload, format="json", HTTP_HOST=host)
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED

        # 6th attempt must be locked out with 429 RATE_LIMITED
        resp_limited = client.post(url, payload, format="json", HTTP_HOST=host)
        assert resp_limited.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        data = resp_limited.json()
        assert data["error"]["code"] == "RATE_LIMITED"
        assert "retryAfter" in data["error"]
        assert data["error"]["retryAfter"] > 0
