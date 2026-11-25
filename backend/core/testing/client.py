"""Tenant-aware test client automatically configuring Host, cookies, and CSRF headers."""

from typing import Any

from rest_framework.test import APIClient

from core.sessions.cookie_helpers import COOKIE_NAMES, CSRF_COOKIE_NAME

MUTATING_METHODS = {"post", "put", "patch", "delete"}


class TenantClient(APIClient):
    """
    Test client wrapping DRF APIClient to enforce multi-tenant isolation testing:
    - Automatically binds HTTP_HOST for all requests.
    - Sets audience-specific session cookie (__Host-mbr_sid, __Host-adm_sid, __Host-plt_sid).
    - Injects XSRF-TOKEN cookie and X-XSRF-TOKEN header on mutating requests.
    """

    def __init__(
        self,
        host: str = "hotela.getstarehe.com",
        session_token: str | None = None,
        audience: str = "member",
        csrf_token: str = "test-csrf-valid-token-32b",
        **defaults: Any,
    ) -> None:
        super().__init__(**defaults)
        self.host = host
        self.audience = audience
        self.session_token = session_token
        self.csrf_token = csrf_token

        # Set default host header
        self.defaults["HTTP_HOST"] = host

        # Configure session cookie if token provided
        if session_token:
            cookie_name = COOKIE_NAMES.get(audience, "__Host-mbr_sid")
            self.cookies[cookie_name] = session_token

        # Configure default CSRF cookie
        self.cookies[CSRF_COOKIE_NAME] = csrf_token

    def set_host(self, host: str) -> None:
        """Switches request host (simulating cross-tenant or external domain requests)."""
        self.host = host
        self.defaults["HTTP_HOST"] = host

    def set_session(self, raw_token: str, audience: str = "member") -> None:
        """Sets active session token and audience cookie."""
        self.session_token = raw_token
        self.audience = audience
        cookie_name = COOKIE_NAMES.get(audience, "__Host-mbr_sid")
        self.cookies[cookie_name] = raw_token

    def clear_session(self) -> None:
        """Clears all session cookies."""
        for cookie_name in COOKIE_NAMES.values():
            if cookie_name in self.cookies:
                del self.cookies[cookie_name]
        self.session_token = None

    def get(  # type: ignore[override]
        self,
        path: str,
        data: Any = None,
        follow: bool = False,
        **extra: Any,
    ) -> Any:
        return super().get(path, data=data, follow=follow, **extra)

    def post(  # type: ignore[override]
        self,
        path: str,
        data: Any = None,
        format: str | None = None,
        content_type: str | None = None,
        follow: bool = False,
        **extra: Any,
    ) -> Any:
        self._inject_csrf(extra)
        if format is None and (isinstance(data, dict) or isinstance(data, list)):
            format = "json"
        return super().post(
            path, data=data, format=format, content_type=content_type, follow=follow, **extra
        )

    def put(  # type: ignore[override]
        self,
        path: str,
        data: Any = None,
        format: str | None = None,
        content_type: str | None = None,
        follow: bool = False,
        **extra: Any,
    ) -> Any:
        self._inject_csrf(extra)
        if format is None and (isinstance(data, dict) or isinstance(data, list)):
            format = "json"
        return super().put(
            path, data=data, format=format, content_type=content_type, follow=follow, **extra
        )

    def patch(  # type: ignore[override]
        self,
        path: str,
        data: Any = None,
        format: str | None = None,
        content_type: str | None = None,
        follow: bool = False,
        **extra: Any,
    ) -> Any:
        self._inject_csrf(extra)
        if format is None and (isinstance(data, dict) or isinstance(data, list)):
            format = "json"
        return super().patch(
            path, data=data, format=format, content_type=content_type, follow=follow, **extra
        )

    def delete(  # type: ignore[override]
        self,
        path: str,
        data: Any = None,
        format: str | None = None,
        content_type: str | None = None,
        follow: bool = False,
        **extra: Any,
    ) -> Any:
        self._inject_csrf(extra)
        return super().delete(
            path, data=data, format=format, content_type=content_type, follow=follow, **extra
        )

    def _inject_csrf(self, extra: dict[str, Any]) -> None:
        """Injects double-submit CSRF header matching CSRF cookie unless omitted by test."""
        if "HTTP_X_XSRF_TOKEN" not in extra and self.csrf_token:
            extra["HTTP_X_XSRF_TOKEN"] = self.csrf_token
