"""Audience-specific DRF throttling rates preventing DoS and abuse."""

from typing import Any

from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle


class PublicBurstRateThrottle(SimpleRateThrottle):
    """Throttles unauthenticated public endpoints by IP."""

    scope = "public_burst"
    rate = "60/minute"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        ident = self.get_ident(request)
        return f"throttle:public:{ident}"


class MemberRateThrottle(SimpleRateThrottle):
    """Throttles authenticated guest member requests by user ID or IP."""

    scope = "member"
    rate = "300/minute"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        user = request.user
        if user and user.is_authenticated:
            return f"throttle:member:user:{user.id}"
        ident = self.get_ident(request)
        return f"throttle:member:ip:{ident}"


class AdminRateThrottle(SimpleRateThrottle):
    """Throttles staff administrator operations."""

    scope = "admin"
    rate = "600/minute"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        user = request.user
        if user and user.is_authenticated:
            return f"throttle:admin:user:{user.id}"
        ident = self.get_ident(request)
        return f"throttle:admin:ip:{ident}"


class SensitiveActionThrottle(SimpleRateThrottle):
    """Strictly throttles sensitive mutations (MFA, password reset, checkouts)."""

    scope = "sensitive"
    rate = "10/minute"

    def get_cache_key(self, request: Request, view: Any) -> str | None:
        user = request.user
        if user and user.is_authenticated:
            return f"throttle:sensitive:user:{user.id}"
        ident = self.get_ident(request)
        return f"throttle:sensitive:ip:{ident}"
