"""Dynamic multi-tenant CSRF protection middleware implementing double-submit verification."""

import hmac
import logging
from collections.abc import Callable
from urllib.parse import urlparse

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse

from core.csrf.validators import get_tenant_origin_validator
from core.sessions.cookie_helpers import CSRF_COOKIE_NAME

logger = logging.getLogger("starehe.csrf")

SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
CSRF_HEADER_NAME = "HTTP_X_XSRF_TOKEN"

# Public entry endpoints that are exempt from CSRF double-submit
EXEMPT_PATHS = {
    "/healthz",
    "/readyz",
}


class DynamicTenantCsrfMiddleware:
    """
    Enforces double-submit CSRF with dynamic multi-tenant Origin verification (D3):
    1. Compares X-XSRF-TOKEN request header with XSRF-TOKEN cookie in constant time.
    2. Validates Origin/Referer against the active tenant's verified domains or platform allowlist.
    3. Blocks any mutating request failing CSRF verification with 403 CSRF_FAILED.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def _get_platform_hosts(self) -> set[str]:
        hosts = getattr(
            settings,
            "PLATFORM_HOSTS_ALLOWLIST",
            ["platform.getstarehe.com", "localhost", "127.0.0.1"],
        )
        return {str(host).strip().lower() for host in hosts}

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.method in SAFE_METHODS:
            return self.get_response(request)

        # Skip exempt endpoints (health probes, inbound webhooks, OAuth provider callbacks)
        path = request.path_info
        if (
            path in EXEMPT_PATHS
            or path.startswith("/webhooks/")
            or path.startswith("/auth/member/social/callback/")
        ):
            return self.get_response(request)

        # 1. Double-Submit Token Check (Header vs Cookie)
        csrf_header = request.META.get(CSRF_HEADER_NAME)
        csrf_cookie = request.COOKIES.get(CSRF_COOKIE_NAME)

        if not csrf_header or not csrf_cookie:
            logger.warning(
                "CSRF failed: missing header or cookie for %s (has_header=%s, has_cookie=%s)",
                path,
                bool(csrf_header),
                bool(csrf_cookie),
            )
            return self._csrf_failed("CSRF token missing from header or cookie.")

        if not hmac.compare_digest(csrf_header, csrf_cookie):
            logger.warning("CSRF failed: token mismatch for %s", path)
            return self._csrf_failed("CSRF token mismatch.")

        # 2. Dynamic Origin / Referer Verification
        origin = request.headers.get("Origin") or request.headers.get("Referer")
        if origin:
            parsed_origin = urlparse(origin)
            origin_host = (parsed_origin.hostname or "").lower()

            # Check if request is targeting platform namespace
            if path.startswith("/api/v1/platform/") or path.startswith("/auth/platform/"):
                if origin_host not in self._get_platform_hosts():
                    logger.warning("CSRF failed: untrusted platform origin %s", origin_host)
                    return self._csrf_failed(f"Untrusted platform origin: {origin_host}")
            else:
                # Validate against active tenant's registered domains (or shared dev host)
                tenant_id = getattr(request, "tenant_id", None)
                shared_hosts = {
                    str(h).strip().lower()
                    for h in getattr(settings, "SHARED_TENANT_HOSTS", ["localhost", "127.0.0.1"])
                }
                if (
                    getattr(settings, "TENANT_ID_ROUTING_ENABLED", False)
                    and tenant_id
                    and origin_host in shared_hosts
                ):
                    return self.get_response(request)

                validator = get_tenant_origin_validator()
                if validator:
                    if not validator(origin_host, tenant_id):
                        logger.warning(
                            "CSRF failed: origin %s not registered for tenant %s",
                            origin_host,
                            tenant_id,
                        )
                        return self._csrf_failed(f"Untrusted tenant origin: {origin_host}")
                else:
                    # Fallback check against request Host
                    request_host = request.get_host().split(":")[0].lower()
                    if origin_host != request_host:
                        return self._csrf_failed(
                            f"Origin {origin_host} does not match host {request_host}"
                        )

        return self.get_response(request)

    def _csrf_failed(self, reason: str) -> JsonResponse:
        return JsonResponse(
            {
                "error": {
                    "code": "CSRF_FAILED",
                    "message": f"CSRF validation failed: {reason}",
                }
            },
            status=403,
        )
