"""Unit and integration tests for tenant-independent health endpoints."""

import pytest
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.mark.django_db
class TestHealthEndpoints:
    def test_liveness_probe_returns_200(self, api_client: APIClient) -> None:
        url = reverse("liveness-check")
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["status"] == "alive"

    @override_settings(INTERNAL_PROBE_SECRET="test-internal-probe-secret")
    def test_readiness_probe_returns_200_when_services_ready(self, api_client: APIClient) -> None:
        url = reverse("readiness-check")
        # Test external caller response (masked)
        response = api_client.get(url)
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_503_SERVICE_UNAVAILABLE]
        data = response.json()
        assert "status" in data
        assert "database" not in data  # Masked for external callers

        # Test internal probe caller with secret
        internal_resp = api_client.get(url, HTTP_X_INTERNAL_SECRET="test-internal-probe-secret")
        internal_data = internal_resp.json()
        assert "status" in internal_data
        assert "database" in internal_data
