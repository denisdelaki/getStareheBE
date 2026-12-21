"""Google and Apple OpenID Connect social authentication helpers for member accounts."""

import base64
import hashlib
import hmac
import json
import logging
import secrets
import time
from dataclasses import dataclass
from typing import Any, cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request as UrlRequest
from urllib.request import urlopen

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest

from tenants.models import Domain

logger = logging.getLogger("starehe.auth.social")

SUPPORTED_SOCIAL_PROVIDERS = ("google", "apple")
SOCIAL_STATE_CACHE_PREFIX = "starehe:social_state:"
SOCIAL_GRANT_CACHE_PREFIX = "starehe:social_grant:"
JWKS_CACHE_PREFIX = "starehe:social_jwks:"
SOCIAL_STATE_TTL_SECONDS = 600
SOCIAL_GRANT_TTL_SECONDS = 120
JWKS_TTL_SECONDS = 3600

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = {"https://accounts.google.com", "accounts.google.com"}

APPLE_AUTH_URL = "https://appleid.apple.com/auth/authorize"
APPLE_TOKEN_URL = "https://appleid.apple.com/auth/token"  # noqa: S105
APPLE_JWKS_URL = "https://appleid.apple.com/auth/keys"
APPLE_ISSUER = "https://appleid.apple.com"


class SocialAuthError(Exception):
    """Raised when social provider configuration, state, or token verification fails."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class SocialIdentity:
    provider: str
    email: str
    first_name: str
    last_name: str
    email_verified: bool


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding_len = (-len(encoded)) % 4
    return base64.urlsafe_b64decode(encoded + ("=" * padding_len))


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sanitize_return_url(raw: str | None) -> str:
    """Allows only relative in-app redirect paths starting with a single '/'."""
    candidate = (raw or "").strip()
    if not candidate.startswith("/") or candidate.startswith("//") or candidate.startswith("/\\"):
        return "/"
    return candidate


def is_provider_configured(provider: str) -> bool:
    if provider == "google":
        return bool(
            str(getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "")).strip()
            and str(getattr(settings, "GOOGLE_OAUTH_CLIENT_SECRET", "")).strip()
        )
    if provider == "apple":
        return bool(
            str(getattr(settings, "APPLE_OAUTH_CLIENT_ID", "")).strip()
            and str(getattr(settings, "APPLE_OAUTH_TEAM_ID", "")).strip()
            and str(getattr(settings, "APPLE_OAUTH_KEY_ID", "")).strip()
            and str(getattr(settings, "APPLE_OAUTH_PRIVATE_KEY", "")).strip()
        )
    return False


def _allowed_frontend_hosts(tenant_id: str | None) -> set[str]:
    hosts: set[str] = {"localhost", "127.0.0.1"}
    for host in getattr(settings, "SHARED_TENANT_HOSTS", []):
        if host:
            hosts.add(str(host).strip().lower())
    for setting_name in ("CORS_ALLOWED_ORIGINS", "CSRF_TRUSTED_ORIGINS"):
        for origin in getattr(settings, setting_name, []):
            hostname = urlparse(str(origin)).hostname
            if hostname:
                hosts.add(hostname.lower())
    for url_setting in (
        "TENANT_DEV_MEMBER_BASE_URL",
        "TENANT_DEV_PUBLIC_BASE_URL",
        "TENANT_DEV_ADMIN_BASE_URL",
    ):
        hostname = urlparse(str(getattr(settings, url_setting, ""))).hostname
        if hostname:
            hosts.add(hostname.lower())
    if tenant_id:
        for domain_host in Domain.objects.filter(tenant_id=tenant_id, is_verified=True).values_list(
            "host", flat=True
        ):
            hosts.add(str(domain_host).strip().lower())
    return hosts


def resolve_trusted_frontend_origin(request: HttpRequest, tenant_id: str | None) -> str:
    """
    Determines the browser-facing origin for OAuth redirect_uri and callback redirects.
    Only accepts hosts present in the application's trusted allowlist or verified tenant domains.
    """
    allowed_hosts = _allowed_frontend_hosts(tenant_id)

    candidates: list[str] = []
    for header_name in ("Origin", "Referer"):
        raw = request.headers.get(header_name)
        if raw:
            parsed = urlparse(raw)
            if parsed.scheme in {"http", "https"} and parsed.netloc:
                candidates.append(f"{parsed.scheme}://{parsed.netloc}")

    forwarded_host = (request.META.get("HTTP_X_FORWARDED_HOST") or "").split(",")[0].strip()
    if forwarded_host:
        forwarded_proto = (
            (request.META.get("HTTP_X_FORWARDED_PROTO") or "https").split(",")[0].strip()
        )
        scheme = forwarded_proto if forwarded_proto in {"http", "https"} else "https"
        candidates.append(f"{scheme}://{forwarded_host}")

    request_host = request.get_host().strip()
    if request_host:
        candidates.append(f"{request.scheme}://{request_host}")

    for candidate in candidates:
        hostname = (urlparse(candidate).hostname or "").lower()
        if hostname in allowed_hosts:
            return candidate.rstrip("/")

    return f"{request.scheme}://{request_host}".rstrip("/")


def build_member_portal_url(
    frontend_origin: str,
    tenant_id: str,
    path: str,
    query: dict[str, str] | None = None,
) -> str:
    """Builds a tenant-aware member portal URL, preserving /t/<tenantId> on shared hosts."""
    clean_path = "/" + path.lstrip("/")
    hostname = (urlparse(frontend_origin).hostname or "").lower()
    shared_hosts = {
        str(h).strip().lower() for h in getattr(settings, "SHARED_TENANT_HOSTS", [])
    } | {"localhost", "127.0.0.1"}

    if getattr(settings, "TENANT_ID_ROUTING_ENABLED", False) and hostname in shared_hosts:
        prefix = str(getattr(settings, "TENANT_PATH_PREFIX", "/t")).rstrip("/")
        clean_path = f"{prefix}/{tenant_id}{clean_path}"

    qs = f"?{urlencode(query)}" if query else ""
    return f"{frontend_origin.rstrip('/')}{clean_path}{qs}"


def create_social_authorization(
    *,
    provider: str,
    tenant_id: str,
    frontend_origin: str,
    return_url: str | None,
) -> str:
    """Stores single-use OAuth state/nonce/PKCE in cache and returns provider auth URL."""
    if provider not in SUPPORTED_SOCIAL_PROVIDERS:
        raise SocialAuthError("INVALID_PROVIDER", f"Unsupported social provider: {provider}", 400)
    if not is_provider_configured(provider):
        raise SocialAuthError(
            "PROVIDER_NOT_CONFIGURED",
            f"{provider.title()} sign-in is not configured on this environment.",
            503,
        )

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(24)
    code_verifier = secrets.token_urlsafe(48)
    safe_return_url = sanitize_return_url(return_url)
    redirect_uri = f"{frontend_origin.rstrip('/')}/auth/member/social/callback/{provider}"

    cache.set(
        f"{SOCIAL_STATE_CACHE_PREFIX}{_hash_token(state)}",
        {
            "provider": provider,
            "tenant_id": str(tenant_id),
            "frontend_origin": frontend_origin.rstrip("/"),
            "redirect_uri": redirect_uri,
            "return_url": safe_return_url,
            "nonce": nonce,
            "code_verifier": code_verifier,
        },
        timeout=SOCIAL_STATE_TTL_SECONDS,
    )

    if provider == "google":
        challenge = _b64url_encode(hashlib.sha256(code_verifier.encode("ascii")).digest())
        params = {
            "client_id": str(settings.GOOGLE_OAUTH_CLIENT_ID).strip(),
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    params = {
        "client_id": str(settings.APPLE_OAUTH_CLIENT_ID).strip(),
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "response_mode": "form_post",
        "scope": "name email",
        "state": state,
        "nonce": nonce,
    }
    return f"{APPLE_AUTH_URL}?{urlencode(params)}"


def consume_social_state(state: str, provider: str) -> dict[str, Any]:
    """Consumes and validates single-use cached OAuth state."""
    if not state:
        raise SocialAuthError("INVALID_STATE", "Missing OAuth state.", 400)
    cache_key = f"{SOCIAL_STATE_CACHE_PREFIX}{_hash_token(state)}"
    payload = cache.get(cache_key)
    cache.delete(cache_key)
    if not isinstance(payload, dict) or payload.get("provider") != provider:
        raise SocialAuthError("INVALID_STATE", "Social login session expired or invalid.", 400)
    return payload


def build_apple_client_secret() -> str:
    """Signs a short-lived ES256 client_secret JWT for Apple Sign In token exchange."""
    client_id = str(settings.APPLE_OAUTH_CLIENT_ID).strip()
    team_id = str(settings.APPLE_OAUTH_TEAM_ID).strip()
    key_id = str(settings.APPLE_OAUTH_KEY_ID).strip()
    raw_key = str(settings.APPLE_OAUTH_PRIVATE_KEY).strip().replace("\\n", "\n")

    now = int(time.time())
    header = _b64url_encode(
        json.dumps({"alg": "ES256", "kid": key_id, "typ": "JWT"}, separators=(",", ":")).encode()
    )
    claims = _b64url_encode(
        json.dumps(
            {
                "iss": team_id,
                "iat": now,
                "exp": now + 300,
                "aud": APPLE_ISSUER,
                "sub": client_id,
            },
            separators=(",", ":"),
        ).encode()
    )
    signing_input = f"{header}.{claims}".encode("ascii")

    private_key = serialization.load_pem_private_key(raw_key.encode("utf-8"), password=None)
    if not isinstance(private_key, ec.EllipticCurvePrivateKey):
        raise SocialAuthError("PROVIDER_NOT_CONFIGURED", "Apple private key must be EC P-256.", 500)

    der_sig = private_key.sign(signing_input, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der_sig)
    raw_sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    return f"{header}.{claims}.{_b64url_encode(raw_sig)}"


def _http_json(
    url: str,
    *,
    method: str = "GET",
    form_data: dict[str, str] | None = None,
) -> dict[str, Any]:
    headers = {"Accept": "application/json"}
    body: bytes | None = None
    if form_data is not None:
        body = urlencode(form_data).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if not url.startswith("https://"):
        raise SocialAuthError("PROVIDER_ERROR", "Unsupported provider endpoint scheme.", 502)
    req = UrlRequest(url, data=body, headers=headers, method=method)  # noqa: S310
    try:
        with urlopen(req, timeout=10) as resp:  # noqa: S310
            return cast(dict[str, Any], json.loads(resp.read().decode("utf-8")))
    except (HTTPError, URLError, json.JSONDecodeError) as exc:
        logger.warning("Social OAuth HTTP call to %s failed: %s", url, exc)
        raise SocialAuthError(
            "PROVIDER_ERROR",
            "Unable to verify authentication with the identity provider.",
            502,
        ) from exc


def _get_jwks(provider: str, *, force_refresh: bool = False) -> list[dict[str, Any]]:
    cache_key = f"{JWKS_CACHE_PREFIX}{provider}"
    if not force_refresh:
        cached = cache.get(cache_key)
        if isinstance(cached, list):
            return cached

    jwks_url = GOOGLE_JWKS_URL if provider == "google" else APPLE_JWKS_URL
    data = _http_json(jwks_url)
    keys = data.get("keys")
    if not isinstance(keys, list):
        raise SocialAuthError("PROVIDER_ERROR", "Provider JWKS payload is invalid.", 502)
    cache.set(cache_key, keys, timeout=JWKS_TTL_SECONDS)
    return keys


def verify_oidc_id_token(
    *,
    id_token: str,
    provider: str,
    expected_audience: str,
    expected_nonce: str,
) -> dict[str, Any]:
    """Verifies RS256 OIDC ID token signature against provider JWKS and standard claims."""
    parts = id_token.split(".")
    if len(parts) != 3:
        raise SocialAuthError("PROVIDER_ERROR", "Malformed identity token.", 401)
    header_b64, payload_b64, sig_b64 = parts

    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        signature = _b64url_decode(sig_b64)
    except Exception as exc:
        raise SocialAuthError("PROVIDER_ERROR", "Malformed identity token encoding.", 401) from exc

    if header.get("alg") != "RS256":
        raise SocialAuthError("PROVIDER_ERROR", "Unsupported identity token algorithm.", 401)

    kid = header.get("kid")
    keys = _get_jwks(provider)
    jwk = next((k for k in keys if k.get("kid") == kid), None)
    if jwk is None:
        keys = _get_jwks(provider, force_refresh=True)
        jwk = next((k for k in keys if k.get("kid") == kid), None)
    if jwk is None or jwk.get("kty") != "RSA":
        raise SocialAuthError("PROVIDER_ERROR", "Matching signing key not found.", 401)

    n_int = int.from_bytes(_b64url_decode(str(jwk["n"])), "big")
    e_int = int.from_bytes(_b64url_decode(str(jwk["e"])), "big")
    public_key = rsa.RSAPublicNumbers(e_int, n_int).public_key()
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

    try:
        public_key.verify(signature, signing_input, padding.PKCS1v15(), hashes.SHA256())
    except InvalidSignature as exc:
        raise SocialAuthError("PROVIDER_ERROR", "Invalid identity token signature.", 401) from exc

    now = int(time.time())
    iss = str(claims.get("iss") or "")
    valid_issuers = GOOGLE_ISSUERS if provider == "google" else {APPLE_ISSUER}
    if iss not in valid_issuers:
        raise SocialAuthError("PROVIDER_ERROR", "Invalid identity token issuer.", 401)

    aud = claims.get("aud")
    if isinstance(aud, list):
        aud_valid = expected_audience in aud
    else:
        aud_valid = str(aud or "") == expected_audience
    if not aud_valid:
        raise SocialAuthError("PROVIDER_ERROR", "Invalid identity token audience.", 401)

    exp = int(claims.get("exp") or 0)
    if exp < now - 60:
        raise SocialAuthError("PROVIDER_ERROR", "Identity token has expired.", 401)

    token_nonce = str(claims.get("nonce") or "")
    if not token_nonce or not hmac.compare_digest(token_nonce, expected_nonce):
        raise SocialAuthError("PROVIDER_ERROR", "Invalid identity token nonce.", 401)

    return cast(dict[str, Any], claims)


def exchange_provider_code(
    *,
    provider: str,
    code: str,
    state_payload: dict[str, Any],
    apple_user_json: str | None = None,
) -> SocialIdentity:
    """Exchanges an OAuth authorization code with Google or Apple and verifies identity."""
    if not code:
        raise SocialAuthError("PROVIDER_ERROR", "Missing authorization code.", 400)

    redirect_uri = str(state_payload["redirect_uri"])
    expected_nonce = str(state_payload["nonce"])

    if provider == "google":
        client_id = str(settings.GOOGLE_OAUTH_CLIENT_ID).strip()
        token_res = _http_json(
            GOOGLE_TOKEN_URL,
            method="POST",
            form_data={
                "code": code,
                "client_id": client_id,
                "client_secret": str(settings.GOOGLE_OAUTH_CLIENT_SECRET).strip(),
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": str(state_payload["code_verifier"]),
            },
        )
    else:
        client_id = str(settings.APPLE_OAUTH_CLIENT_ID).strip()
        token_res = _http_json(
            APPLE_TOKEN_URL,
            method="POST",
            form_data={
                "code": code,
                "client_id": client_id,
                "client_secret": build_apple_client_secret(),
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )

    id_token = str(token_res.get("id_token") or "")
    if not id_token:
        raise SocialAuthError("PROVIDER_ERROR", "Provider did not return an ID token.", 502)

    claims = verify_oidc_id_token(
        id_token=id_token,
        provider=provider,
        expected_audience=client_id,
        expected_nonce=expected_nonce,
    )

    email = str(claims.get("email") or "").strip().lower()
    if not email:
        raise SocialAuthError("PROVIDER_ERROR", "Provider did not supply an email address.", 400)

    raw_verified = claims.get("email_verified")
    email_verified = raw_verified is True or str(raw_verified).lower() == "true"
    if provider == "google" and not email_verified:
        raise SocialAuthError(
            "EMAIL_NOT_VERIFIED",
            "Please verify your Google email address before continuing.",
            403,
        )

    first_name = str(claims.get("given_name") or "").strip()
    last_name = str(claims.get("family_name") or "").strip()

    if provider == "apple" and apple_user_json:
        try:
            user_info = json.loads(apple_user_json)
            name_obj = user_info.get("name") if isinstance(user_info, dict) else None
            if isinstance(name_obj, dict):
                first_name = first_name or str(name_obj.get("firstName") or "").strip()
                last_name = last_name or str(name_obj.get("lastName") or "").strip()
        except json.JSONDecodeError:
            pass

    return SocialIdentity(
        provider=provider,
        email=email,
        first_name=first_name[:150],
        last_name=last_name[:150],
        email_verified=email_verified,
    )


def create_social_grant(*, tenant_id: str, identity: SocialIdentity) -> str:
    """Issues a short-lived single-use opaque grant code bound to the tenant."""
    grant_code = secrets.token_urlsafe(32)
    cache.set(
        f"{SOCIAL_GRANT_CACHE_PREFIX}{_hash_token(grant_code)}",
        {
            "tenant_id": str(tenant_id),
            "provider": identity.provider,
            "email": identity.email,
            "first_name": identity.first_name,
            "last_name": identity.last_name,
            "email_verified": identity.email_verified,
        },
        timeout=SOCIAL_GRANT_TTL_SECONDS,
    )
    return grant_code


def consume_social_grant(*, grant_code: str, tenant_id: str) -> SocialIdentity:
    """Consumes a single-use grant code and enforces strict tenant binding."""
    if not grant_code:
        raise SocialAuthError("INVALID_GRANT", "Authorization grant code is required.", 400)
    cache_key = f"{SOCIAL_GRANT_CACHE_PREFIX}{_hash_token(grant_code)}"
    payload = cache.get(cache_key)
    cache.delete(cache_key)
    if not isinstance(payload, dict):
        raise SocialAuthError("INVALID_GRANT", "Social sign-in grant is invalid or expired.", 401)
    if not hmac.compare_digest(str(payload.get("tenant_id") or ""), str(tenant_id)):
        raise SocialAuthError("TENANT_MISMATCH", "Social grant does not match tenant.", 403)
    return SocialIdentity(
        provider=str(payload.get("provider") or ""),
        email=str(payload.get("email") or ""),
        first_name=str(payload.get("first_name") or ""),
        last_name=str(payload.get("last_name") or ""),
        email_verified=bool(payload.get("email_verified", True)),
    )
