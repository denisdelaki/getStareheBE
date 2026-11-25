"""Host-to-Tenant resolution middleware with Redis caching, RLS binding, and proxy defense."""

import hmac
import logging
from collections.abc import Callable

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest, HttpResponse, JsonResponse

from core.tenancy.context import set_active_tenant_id
from core.tenancy.resolvers import get_domain_resolver
from core.tenancy.rls import set_db_tenant_context

logger = logging.getLogger("starehe.tenancy")

DOMAIN_CACHE_PREFIX = "starehe:domain:"
CACHE_TTL_HIT = 300  # 5 minutes for valid domain mappings
CACHE_TTL_NEGATIVE = 60  # 1 minute negative cache for unknown hosts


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
        # Exclude tenant-independent endpoints (health probes, docs, static, admin)
        path = request.path_info
        if (
            path in ["/healthz", "/readyz"]
            or path.startswith("/static/")
            or path.startswith("/media/")
            or path.startswith("/api/docs")
            or path.startswith("/api/schema")
            or path.startswith("/api/redoc")
            or path.startswith("/api/v1/platform/")
            or path.startswith("/auth/platform/")
            or path.startswith("/webhooks/")
        ):
            set_active_tenant_id(None)
            set_db_tenant_context(None)
            return self.get_response(request)

        # 1. Resolve authoritative Host (reject unverified X-Forwarded-Host)
        host = self._resolve_host(request)
        if not host:
            return JsonResponse(
                {"error": {"code": "INVALID_HOST", "message": "Host header is required."}},
                status=400,
            )

        # 2. Lookup Tenant in Redis Cache or Database
        tenant_info = self._get_tenant_info(host)
        if tenant_info is None:
            not_found_res = JsonResponse(
                {"error": {"code": "NOT_FOUND", "message": f"Unknown tenant domain: '{host}'."}},
                status=404,
            )
            not_found_res["Cache-Control"] = "no-cache, no-store, must-revalidate"
            return not_found_res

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
        return raw_host.split(":")[0].strip().lower()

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
