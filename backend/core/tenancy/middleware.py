"""Host-to-Tenant resolution middleware with Redis caching, RLS binding, and proxy defense."""

import hmac
import logging
import re
from collections.abc import Callable
from urllib.parse import urlparse

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest, HttpResponse, JsonResponse

from core.tenancy.context import set_active_tenant_id
from core.tenancy.resolvers import get_domain_resolver, get_tenant_identifier_resolver
from core.tenancy.rls import set_db_tenant_context

logger = logging.getLogger("starehe.tenancy")

DOMAIN_CACHE_PREFIX = "starehe:domain:"
TENANT_KEY_CACHE_PREFIX = "starehe:tenant_key:"
CACHE_TTL_HIT = 300  # 5 minutes for valid domain mappings
CACHE_TTL_NEGATIVE = 60  # 1 minute negative cache for unknown hosts

# Matches /t/<tenantId>/api/... or /t/<tenantId>/auth/... on incoming backend requests
TENANT_API_PATH_RE = re.compile(r"^/t/([^/]+)(/(?:api|auth)/.*)$")
# Matches /t/<tenantId> or /t/<tenantId>/... inside a Referer URL path
REFERER_TENANT_PATH_RE = re.compile(r"^/t/([^/]+)(?:/|$)")


class TenantResolutionMiddleware:
    """
    Resolves the active tenant from the HTTP Host header:
    - Protects against forwarded-host spoofing (verifies proxy shared-secret in constant time).
    - Caches domain -> (tenant_id, status) mappings in Redis with negative caching.
    - Rejects unknown domains with 404.
    - Enforces tenant suspension (allows public resolve endpoints to inform client).
    - Binds tenant_id to ContextVar and PostgreSQL 'app.tenant_id' RLS session setting.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response
        self.proxy_secret = getattr(settings, "TRUSTED_PROXY_SECRET", "")
        self.proxy_secret_header = getattr(settings, "TRUSTED_PROXY_HEADER", "HTTP_X_PROXY_SECRET")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        # Optional path-prefixed API routing: /t/<tenantId>/api/... or /t/<tenantId>/auth/...
        path = request.path_info
        explicit_path_tenant_key: str | None = None
        if getattr(settings, "TENANT_ID_ROUTING_ENABLED", False):
            path_match = TENANT_API_PATH_RE.match(path)
            if path_match:
                explicit_path_tenant_key = path_match.group(1).strip()
                rewritten_path = path_match.group(2)
                request.path_info = rewritten_path
                request.path = rewritten_path
                path = rewritten_path

        # Exclude tenant-independent endpoints (health probes, docs, static, platform)
        if (
            path in ["/healthz", "/readyz"]
            or path.startswith("/static/")
            or path.startswith("/media/")
            or path.startswith("/api/docs")
            or path.startswith("/api/schema")
            or path.startswith("/api/redoc")
            or path.startswith("/api/v1/platform/")
            or path.startswith("/auth/platform/")
            or path.startswith("/auth/member/social/callback/")
            or path.startswith("/webhooks/")
        ):
            set_active_tenant_id(None)
            set_db_tenant_context(None)
            return self.get_response(request)

        # 1. Resolve Tenant via explicit /t/<tenantId> path, shared-host tenant key, or Host
        tenant_info: tuple[str, str] | None = None
        if explicit_path_tenant_key:
            tenant_info = self._get_tenant_info_by_identifier(explicit_path_tenant_key)
            if tenant_info is None:
                return self._not_found_response(f"Unknown tenant: '{explicit_path_tenant_key}'.")
        else:
            host = self._resolve_host(request)
            if not host:
                return JsonResponse(
                    {"error": {"code": "INVALID_HOST", "message": "Host header is required."}},
                    status=400,
                )

            if getattr(settings, "TENANT_ID_ROUTING_ENABLED", False):
                tenant_key = self._extract_explicit_tenant_key(request)
                if tenant_key:
                    tenant_info = self._get_tenant_info_by_identifier(tenant_key)
                    if tenant_info is None:
                        return self._not_found_response(f"Unknown tenant: '{tenant_key}'.")

            if tenant_info is None:
                tenant_info = self._get_tenant_info(host)
                if tenant_info is None:
                    if (
                        getattr(settings, "TENANT_ID_ROUTING_ENABLED", False)
                        and host in self._get_shared_tenant_hosts()
                    ):
                        return self._not_found_response(
                            f"Tenant context is required for shared host '{host}'. "
                            "Use /t/<tenantId> or provide X-Tenant-Id / X-Tenant-Slug."
                        )
                    return self._not_found_response(f"Unknown tenant domain: '{host}'.")

        tenant_id, tenant_status = tenant_info

        # 3. Check Tenant Status (Suspended / Inactive handling)
        if tenant_status == "suspended":
            res = JsonResponse(
                {
                    "error": {
                        "code": "TENANT_SUSPENDED",
                        "message": "This property portal is currently suspended.",
                        "fields": [],
                    }
                },
                status=403,
            )
            res["Cache-Control"] = "no-cache, no-store, must-revalidate"
            return res

        # 4. Bind Tenant Context (Layer 1 ContextVar + Layer 3 Database RLS)
        set_active_tenant_id(tenant_id)
        set_db_tenant_context(tenant_id)
        request.tenant_id = tenant_id  # type: ignore[attr-defined]
        request.tenant_status = tenant_status  # type: ignore[attr-defined]

        try:
            return self.get_response(request)
        finally:
            set_db_tenant_context(None)

    def _resolve_host(self, request: HttpRequest) -> str:
        """Derives verified host. Inspects X-Forwarded-Host ONLY when trusted proxy proof passes."""
        forwarded_host = request.META.get("HTTP_X_FORWARDED_HOST")
        if forwarded_host:
            # Verify proxy secret in constant time
            if self.proxy_secret:
                provided_secret = request.META.get(self.proxy_secret_header, "")
                if hmac.compare_digest(str(provided_secret), self.proxy_secret):
                    return str(forwarded_host).split(",")[0].strip().lower()
            # Default deny: unverified X-Forwarded-Host is discarded
            logger.warning("Ignored unverified X-Forwarded-Host: %s", forwarded_host)

        # Use standard HTTP Host (without port)
        raw_host = str(request.get_host())
        host = raw_host.split(":")[0].strip().lower()

        # In local development only, if the request arrived on bare localhost / 127.0.0.1
        # (e.g. direct cross-origin call from http://<slug>.localhost:4200 to 127.0.0.1:8000),
        # resolve a subdomain from Origin/Referer when no explicit tenant ID was provided.
        if getattr(settings, "ALLOW_DEV_ORIGIN_TENANT_FALLBACK", False) and host in {
            "localhost",
            "127.0.0.1",
        }:
            dev_base = str(getattr(settings, "TENANT_DEV_BASE_DOMAIN", "localhost")).strip().lower()
            origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
            if origin:
                origin_host = (urlparse(origin).hostname or "").strip().lower()
                if origin_host.endswith(f".{dev_base}"):
                    return origin_host

        return host

    def _get_shared_tenant_hosts(self) -> set[str]:
        hosts = getattr(settings, "SHARED_TENANT_HOSTS", ["localhost", "127.0.0.1"])
        return {str(h).strip().lower() for h in hosts}

    def _extract_explicit_tenant_key(self, request: HttpRequest) -> str | None:
        """Extracts tenant UUID/slug from ?tenantId=, headers, or /t/<id> Referer."""
        query_id = (
            request.GET.get("tenantId")
            or request.GET.get("tenant_id")
            or request.GET.get("tenant")
            or ""
        ).strip()
        if query_id:
            return query_id

        header_id = (
            request.META.get("HTTP_X_TENANT_ID") or request.META.get("HTTP_X_TENANT_SLUG") or ""
        ).strip()
        if header_id:
            return header_id

        referer = request.headers.get("Referer") or ""
        if referer:
            parsed_ref = urlparse(referer)
            ref_match = REFERER_TENANT_PATH_RE.match(parsed_ref.path or "")
            if ref_match:
                return ref_match.group(1).strip()

        return None

    def _not_found_response(self, message: str) -> JsonResponse:
        not_found_res = JsonResponse(
            {"error": {"code": "NOT_FOUND", "message": message}},
            status=404,
        )
        not_found_res["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return not_found_res

    def _get_tenant_info_by_identifier(self, identifier: str) -> tuple[str, str] | None:
        """Fetches (tenant_id, status) by tenant UUID or slug via inverted resolver."""
        cache_key = f"{TENANT_KEY_CACHE_PREFIX}{identifier.lower()}"
        cached = cache.get(cache_key)

        if cached == "__NEGATIVE__":
            return None
        if cached is not None:
            return cached  # type: ignore[no-any-return]

        try:
            resolver = get_tenant_identifier_resolver()
            if resolver:
                info = resolver(identifier)
                if info:
                    cache.set(cache_key, info, timeout=CACHE_TTL_HIT)
                    return info
                cache.set(cache_key, "__NEGATIVE__", timeout=CACHE_TTL_NEGATIVE)
                return None
            return None
        except Exception as exc:
            logger.error("Failed to query tenant by identifier '%s': %s", identifier, exc)
            return None

    def _get_tenant_info(self, host: str) -> tuple[str, str] | None:
        """Fetches (tenant_id, status) from Redis with negative caching."""
        cache_key = f"{DOMAIN_CACHE_PREFIX}{host}"
        cached = cache.get(cache_key)

        if cached == "__NEGATIVE__":
            return None
        if cached is not None:
            return cached  # type: ignore[no-any-return]

        # Query Database via inverted resolver
        try:
            resolver = get_domain_resolver()
            if resolver:
                info = resolver(host)
                if info:
                    cache.set(cache_key, info, timeout=CACHE_TTL_HIT)
                    return info
                else:
                    cache.set(cache_key, "__NEGATIVE__", timeout=CACHE_TTL_NEGATIVE)
                    return None
            return None
        except Exception as exc:
            logger.error("Failed to query domain mapping for %s: %s", host, exc)
            return None
