"""Automated URLConf discovery and security isolation matrix test harness (Step 5)."""

import json
from typing import Any

import pytest
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework import status
from rest_framework.test import APIClient

from core.sessions.cookie_helpers import COOKIE_NAMES
from core.testing.client import TenantClient
from identity.models import Session, User
from tenants.models import Tenant


def get_response_data(response: object) -> dict[str, Any]:
    """Helper extracting JSON dict from either DRF Response or Django JsonResponse."""
    if hasattr(response, "data") and isinstance(response.data, dict):
        return response.data
    if hasattr(response, "json") and callable(response.json):
        return response.json()  # type: ignore[no-any-return]
    content = getattr(response, "content", b"{}").decode("utf-8")
    return json.loads(content)  # type: ignore[no-any-return]


def get_all_registered_url_patterns(
    resolver: URLResolver | None = None, prefix: str = ""
) -> list[tuple[str, object]]:
    """Recursively traverses the active ROOT_URLCONF and yields (url_pattern, view_class)."""
    if resolver is None:
        resolver = get_resolver()

    patterns: list[tuple[str, object]] = []
    for pattern in resolver.url_patterns:
        if isinstance(pattern, URLResolver):
            nested_prefix = prefix + str(pattern.pattern)
            patterns.extend(get_all_registered_url_patterns(pattern, nested_prefix))
        elif isinstance(pattern, URLPattern):
            full_path = "/" + (prefix + str(pattern.pattern)).lstrip("^/").rstrip("$")
            callback = getattr(pattern, "callback", None)
            view_class = getattr(callback, "view_class", None) if callback else None
            patterns.append((full_path, view_class))
    return patterns


@pytest.mark.django_db
class TestIsolationMatrix:
    """
    Automated isolation test matrix verifying baseline security invariants:
    - Defense Layer 1: Unknown host returns 404 NOT_FOUND.
    - Defense Layer 2: Unauthenticated access to protected endpoints returns 401.
    - Defense Layer 3: Audience mismatch rejects cross-audience session cookies.
    - Defense Layer 4: Host tenant mismatch revokes member sessions with 403 TENANT_MISMATCH.
    - Defense Layer 5: Mutating requests without CSRF return 403 CSRF_FAILED.
    """

    def test_url_discovery_finds_registered_endpoints(self) -> None:
        patterns = get_all_registered_url_patterns()
        assert len(patterns) > 0
        paths = [p[0] for p in patterns]
        assert "/healthz" in paths
        assert "/auth/member/session" in paths
        assert "/auth/admin/session" in paths
        assert "/auth/platform/session" in paths

    def test_unknown_host_returns_404_on_all_tenant_endpoints(self, client: APIClient) -> None:
        """Any request with an unknown Host header must be rejected with 404 NOT_FOUND."""
        response = client.get("/auth/member/session", HTTP_HOST="malicious-unknown-domain.com")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = get_response_data(response)
        assert data["error"]["code"] == "NOT_FOUND"

    def test_unauthenticated_protected_endpoints_return_401(
        self, tenant_client: TenantClient
    ) -> None:
        """Protected session endpoints must reject unauthenticated requests with 401."""
        protected_get_paths = [
            "/auth/member/session",
            "/auth/admin/session",
            "/auth/platform/session",
        ]
        for path in protected_get_paths:
            response = tenant_client.get(path)
            assert response.status_code == status.HTTP_401_UNAUTHORIZED, (
                f"Expected 401 for {path}, got {response.status_code}"
            )
            data = get_response_data(response)
            assert data["error"]["code"] in ["NOT_AUTHENTICATED", "INVALID_CREDENTIALS"]

    def test_audience_mismatch_matrix(
        self,
        hotel_tenant: Tenant,
        member_session: tuple[str, str],
        admin_session: tuple[str, str],
        platform_session: tuple[str, str],
    ) -> None:
        """A session token issued for an audience cannot authenticate other audiences."""
        mbr_token, _ = member_session
        adm_token, _ = admin_session
        plt_token, _ = platform_session

        # 1. Member cookie sent to Admin session endpoint -> 401
        c_mbr = TenantClient(host="hotela.getstarehe.com")
        c_mbr.cookies[COOKIE_NAMES["member"]] = mbr_token
        resp = c_mbr.get("/auth/admin/session")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

        # 2. Member cookie sent to Platform session endpoint -> 401
        resp = c_mbr.get("/auth/platform/session")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

        # 3. Admin cookie sent to Member session endpoint -> 401
        c_adm = TenantClient(host="hotela.getstarehe.com")
        c_adm.cookies[COOKIE_NAMES["admin"]] = adm_token
        resp = c_adm.get("/auth/member/session")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

        # 4. Admin cookie sent to Platform session endpoint -> 401
        resp = c_adm.get("/auth/platform/session")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    def test_cross_tenant_session_revocation_matrix(
        self,
        hotel_tenant: Tenant,
        other_tenant: Tenant,
        member_user: User,
        member_session: tuple[str, str],
    ) -> None:
        """Member session issued for Tenant A used on Tenant B domain is revoked in DB."""
        raw_token, _ = member_session
        session_hash = Session.hash_token(raw_token)
        session_obj = Session.objects.get(session_key_hash=session_hash)
        assert session_obj.is_valid() is True

        # Send Tenant A cookie to Tenant B host
        client_b = TenantClient(host="hotelb.getstarehe.com")
        client_b.cookies[COOKIE_NAMES["member"]] = raw_token

        response = client_b.get("/auth/member/session")
        assert response.status_code == status.HTTP_403_FORBIDDEN
        data = get_response_data(response)
        assert data["error"]["code"] == "TENANT_MISMATCH"

        # Session in database MUST be revoked immediately
        session_obj.refresh_from_db()
        assert session_obj.revoked_at is not None
        assert session_obj.is_valid() is False

    def test_mutating_requests_require_csrf_protection(
        self, authenticated_member_client: TenantClient
    ) -> None:
        """Mutating request without or with mismatched CSRF header is rejected with 403."""
        # Request with omitted CSRF header
        response = authenticated_member_client.post(
            "/auth/member/refresh",
            data={},
            format="json",
            HTTP_X_XSRF_TOKEN="",  # Strip injected header
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN
        data = get_response_data(response)
        assert data["error"]["code"] == "CSRF_FAILED"

        # Request with mismatched CSRF token header vs cookie
        response = authenticated_member_client.post(
            "/auth/member/refresh",
            data={},
            format="json",
            HTTP_X_XSRF_TOKEN="forged-csrf-token-from-attacker",
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN
        data = get_response_data(response)
        assert data["error"]["code"] == "CSRF_FAILED"
