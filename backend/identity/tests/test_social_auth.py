"""Tests for Google and Apple member OAuth start, callback, token verification, and exchange."""

import base64
import json
import time
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework import status

from core.sessions.cookie_helpers import COOKIE_NAMES, CSRF_COOKIE_NAME
from core.testing.client import TenantClient
from identity.models import Session, User
from identity.social import build_apple_client_secret, verify_oidc_id_token
from tenants.models import Domain, Tenant


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _int_to_b64url(val: int) -> str:
    length = (val.bit_length() + 7) // 8
    return _b64url(val.to_bytes(length, "big"))


def _generate_rsa_jwk_and_private_key() -> tuple[rsa.RSAPrivateKey, dict[str, Any]]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_numbers = private_key.public_key().public_numbers()
    jwk = {
        "kty": "RSA",
        "kid": "test-kid-1",
        "alg": "RS256",
        "use": "sig",
        "n": _int_to_b64url(pub_numbers.n),
        "e": _int_to_b64url(pub_numbers.e),
    }
    return private_key, jwk


def _sign_rs256_jwt(private_key: rsa.RSAPrivateKey, claims: dict[str, Any]) -> str:
    header = _b64url(
        json.dumps({"alg": "RS256", "kid": "test-kid-1", "typ": "JWT"}).encode("utf-8")
    )
    payload = _b64url(json.dumps(claims).encode("utf-8"))
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{header}.{payload}.{_b64url(sig)}"


def _generate_ec_p256_pem() -> str:
    ec_key = ec.generate_private_key(ec.SECP256R1())
    return ec_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")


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
def other_tenant() -> Tenant:
    tenant = Tenant.objects.create(
        name="Coast Resort",
        slug="coast-resort",
        business_type="hotel",
        status="active",
    )
    Domain.objects.create(
        tenant=tenant,
        host="coast.getstarehe.com",
        kind="platform_subdomain",
        is_verified=True,
    )
    return tenant


@pytest.mark.django_db
class TestMemberSocialAuth:
    def setup_method(self) -> None:
        cache.clear()

    @override_settings(
        GOOGLE_OAUTH_CLIENT_ID="",
        GOOGLE_OAUTH_CLIENT_SECRET="",
        TENANT_ID_ROUTING_ENABLED=True,
        SHARED_TENANT_HOSTS=["starehe-member-portal-zeta.vercel.app", "getstarehebe.onrender.com"],
    )
    def test_unconfigured_provider_redirects_browser_and_returns_503_for_api(
        self, tenant_hotel: Tenant
    ) -> None:
        client = TenantClient(host="getstarehebe.onrender.com")

        res_browser = client.get(
            f"/auth/member/social/google?tenantId={tenant_hotel.id}",
            HTTP_X_FORWARDED_HOST="starehe-member-portal-zeta.vercel.app",
            HTTP_X_FORWARDED_PROTO="https",
        )
        assert res_browser.status_code == status.HTTP_302_FOUND
        location = res_browser["Location"]
        assert location.startswith(
            f"https://starehe-member-portal-zeta.vercel.app/t/{tenant_hotel.id}/login"
        )
        assert "error=provider_not_configured" in location

        res_api = client.post(
            f"/auth/member/social/start?tenantId={tenant_hotel.id}",
            {"provider": "google"},
            format="json",
        )
        assert res_api.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert res_api.json()["error"]["code"] == "PROVIDER_NOT_CONFIGURED"

    @override_settings(
        GOOGLE_OAUTH_CLIENT_ID="google-client-123",
        GOOGLE_OAUTH_CLIENT_SECRET="google-secret-456",  # noqa: S106
        TENANT_ID_ROUTING_ENABLED=True,
        SHARED_TENANT_HOSTS=["starehe-member-portal-zeta.vercel.app", "getstarehebe.onrender.com"],
    )
    def test_google_oauth_flow_creates_member_and_sets_host_only_session_cookie(
        self,
        tenant_hotel: Tenant,
        other_tenant: Tenant,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        private_key, jwk = _generate_rsa_jwk_and_private_key()
        client = TenantClient(host="getstarehebe.onrender.com")

        # 1. Start Google OAuth with unsafe returnUrl (must be sanitized to '/')
        start_res = client.get(
            f"/auth/member/social/google?tenantId={tenant_hotel.id}&returnUrl=//evil.example",
            HTTP_X_FORWARDED_HOST="starehe-member-portal-zeta.vercel.app",
            HTTP_X_FORWARDED_PROTO="https",
        )
        assert start_res.status_code == status.HTTP_302_FOUND
        auth_url = urlparse(start_res["Location"])
        assert auth_url.netloc == "accounts.google.com"
        auth_qs = parse_qs(auth_url.query)
        assert auth_qs["client_id"] == ["google-client-123"]
        assert auth_qs["redirect_uri"] == [
            "https://starehe-member-portal-zeta.vercel.app/auth/member/social/callback/google"
        ]
        state = auth_qs["state"][0]
        nonce = auth_qs["nonce"][0]

        id_token = _sign_rs256_jwt(
            private_key,
            {
                "iss": "https://accounts.google.com",
                "aud": "google-client-123",
                "exp": int(time.time()) + 300,
                "nonce": nonce,
                "email": "Wanjiku.Mwangi@Example.com",
                "email_verified": True,
                "given_name": "Wanjiku",
                "family_name": "Mwangi",
            },
        )

        def fake_http_json(
            url: str, *, method: str = "GET", form_data: dict[str, str] | None = None
        ) -> dict[str, Any]:
            if "googleapis.com/token" in url:
                assert form_data is not None
                assert form_data["code"] == "google-auth-code-1"
                return {"id_token": id_token}
            if "googleapis.com/oauth2/v3/certs" in url:
                return {"keys": [jwk]}
            raise AssertionError(f"Unexpected HTTP URL: {url}")

        monkeypatch.setattr("identity.social._http_json", fake_http_json)

        # 2. Callback verifies ID token and redirects to member-portal /auth/callback with grantCode
        cb_res = client.get(
            f"/auth/member/social/callback/google?code=google-auth-code-1&state={state}",
            HTTP_X_FORWARDED_HOST="starehe-member-portal-zeta.vercel.app",
            HTTP_X_FORWARDED_PROTO="https",
        )
        assert cb_res.status_code == status.HTTP_302_FOUND
        cb_url = urlparse(cb_res["Location"])
        assert cb_url.netloc == "starehe-member-portal-zeta.vercel.app"
        assert cb_url.path == f"/t/{tenant_hotel.id}/auth/callback"
        cb_qs = parse_qs(cb_url.query)
        grant_code = cb_qs["grantCode"][0]
        assert cb_qs["returnUrl"] == ["/"]

        # Replaying state fails
        replay_state_res = client.get(
            f"/auth/member/social/callback/google?code=google-auth-code-1&state={state}",
        )
        assert replay_state_res.status_code == status.HTTP_400_BAD_REQUEST

        # 3. Cross-tenant exchange is blocked
        cross_res = client.post(
            f"{reverse('auth-member-social-exchange')}?tenantId={other_tenant.id}",
            {"grantCode": grant_code},
            format="json",
            HTTP_ORIGIN="https://starehe-member-portal-zeta.vercel.app",
        )
        assert cross_res.status_code == status.HTTP_403_FORBIDDEN
        assert cross_res.json()["error"]["code"] == "TENANT_MISMATCH"

        # Grant was consumed on failed attempt -> issue a fresh grant and verify
        # happy-path exchange creates user + session cookie
        start_res2 = client.get(
            f"/auth/member/social/google?tenantId={tenant_hotel.id}&returnUrl=/bookings",
            HTTP_X_FORWARDED_HOST="starehe-member-portal-zeta.vercel.app",
            HTTP_X_FORWARDED_PROTO="https",
        )
        qs2 = parse_qs(urlparse(start_res2["Location"]).query)
        state2 = qs2["state"][0]
        nonce2 = qs2["nonce"][0]
        id_token2 = _sign_rs256_jwt(
            private_key,
            {
                "iss": "https://accounts.google.com",
                "aud": "google-client-123",
                "exp": int(time.time()) + 300,
                "nonce": nonce2,
                "email": "wanjiku.mwangi@example.com",
                "email_verified": True,
                "given_name": "Wanjiku",
                "family_name": "Mwangi",
            },
        )
        monkeypatch.setattr(
            "identity.social._http_json",
            lambda url, **kw: {"id_token": id_token2} if "token" in url else {"keys": [jwk]},
        )
        cb_res2 = client.get(
            f"/auth/member/social/callback/google?code=google-auth-code-2&state={state2}"
        )
        cb_qs2 = parse_qs(urlparse(cb_res2["Location"]).query)
        assert cb_qs2["returnUrl"] == ["/bookings"]
        grant_code2 = cb_qs2["grantCode"][0]

        exchange_res = client.post(
            f"{reverse('auth-member-social-exchange')}?tenantId={tenant_hotel.id}",
            {"grantCode": grant_code2},
            format="json",
            HTTP_ORIGIN="https://starehe-member-portal-zeta.vercel.app",
        )
        assert exchange_res.status_code == status.HTTP_200_OK
        body = exchange_res.json()
        assert body["user"]["email"] == "wanjiku.mwangi@example.com"
        assert body["user"]["first_name"] == "Wanjiku"
        assert body["user"]["audience"] == "member"

        # Host-only __Host-mbr_sid cookie set without Domain=
        sid_cookie = exchange_res.cookies[COOKIE_NAMES["member"]]
        assert sid_cookie.value != ""
        assert sid_cookie["domain"] == ""
        assert sid_cookie["secure"] is True
        assert sid_cookie["httponly"] is True
        assert CSRF_COOKIE_NAME in exchange_res.cookies

        created_user = User.objects.get(
            tenant=tenant_hotel, audience="member", email="wanjiku.mwangi@example.com"
        )
        assert created_user.is_email_verified is True
        assert not created_user.has_usable_password()
        assert Session.objects.filter(user=created_user, audience="member").exists()

    @override_settings(
        APPLE_OAUTH_CLIENT_ID="com.getstarehe.member",
        APPLE_OAUTH_TEAM_ID="TEAM123456",
        APPLE_OAUTH_KEY_ID="KEY1234567",
        TENANT_ID_ROUTING_ENABLED=True,
        SHARED_TENANT_HOSTS=["starehe-member-portal-zeta.vercel.app", "getstarehebe.onrender.com"],
    )
    def test_apple_form_post_callback_and_es256_client_secret(
        self,
        tenant_hotel: Tenant,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        apple_pem = _generate_ec_p256_pem()
        private_key, jwk = _generate_rsa_jwk_and_private_key()

        with override_settings(APPLE_OAUTH_PRIVATE_KEY=apple_pem):
            client_secret = build_apple_client_secret()
            assert len(client_secret.split(".")) == 3

            client = TenantClient(host="getstarehebe.onrender.com")
            start_res = client.post(
                f"/auth/member/social/start?tenantId={tenant_hotel.id}",
                {"provider": "apple", "returnUrl": "/loyalty"},
                format="json",
                HTTP_ORIGIN="https://starehe-member-portal-zeta.vercel.app",
            )
            assert start_res.status_code == status.HTTP_200_OK
            auth_qs = parse_qs(urlparse(start_res.json()["authorizationUrl"]).query)
            assert auth_qs["response_mode"] == ["form_post"]
            state = auth_qs["state"][0]
            nonce = auth_qs["nonce"][0]

            apple_id_token = _sign_rs256_jwt(
                private_key,
                {
                    "iss": "https://appleid.apple.com",
                    "aud": "com.getstarehe.member",
                    "exp": int(time.time()) + 300,
                    "nonce": nonce,
                    "email": "amani@privaterelay.appleid.com",
                    "email_verified": "true",
                },
            )
            monkeypatch.setattr(
                "identity.social._http_json",
                lambda url, **kw: (
                    {"id_token": apple_id_token} if "token" in url else {"keys": [jwk]}
                ),
            )

            # Apple POST form_post callback arrives from appleid.apple.com without X-XSRF-TOKEN
            cb_res = client.post(
                "/auth/member/social/callback/apple",
                data=urlencode(
                    {
                        "code": "apple-auth-code-1",
                        "state": state,
                        "user": json.dumps({"name": {"firstName": "Amani", "lastName": "Njoroge"}}),
                    }
                ),
                content_type="application/x-www-form-urlencoded",
                HTTP_ORIGIN="https://appleid.apple.com",
            )
            assert cb_res.status_code == status.HTTP_302_FOUND
            grant_code = parse_qs(urlparse(cb_res["Location"]).query)["grantCode"][0]

            exchange_res = client.post(
                f"{reverse('auth-member-social-exchange')}?tenantId={tenant_hotel.id}",
                {"grantCode": grant_code},
                format="json",
                HTTP_ORIGIN="https://starehe-member-portal-zeta.vercel.app",
            )
            assert exchange_res.status_code == status.HTTP_200_OK
            assert exchange_res.json()["user"]["first_name"] == "Amani"
            assert exchange_res.json()["user"]["last_name"] == "Njoroge"

    def test_verify_oidc_id_token_rejects_bad_nonce(self, monkeypatch: pytest.MonkeyPatch) -> None:
        private_key, jwk = _generate_rsa_jwk_and_private_key()
        token = _sign_rs256_jwt(
            private_key,
            {
                "iss": "https://accounts.google.com",
                "aud": "client-1",
                "exp": int(time.time()) + 300,
                "nonce": "wrong-nonce",
                "email": "a@example.com",
                "email_verified": True,
            },
        )
        monkeypatch.setattr("identity.social._get_jwks", lambda provider, **kw: [jwk])
        with pytest.raises(Exception, match="nonce"):
            verify_oidc_id_token(
                id_token=token,
                provider="google",
                expected_audience="client-1",
                expected_nonce="expected-nonce",
            )
