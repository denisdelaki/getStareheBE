"""Cookie management helpers enforcing host-only __Host- prefix and SameSite security (D3)."""

import secrets
from typing import Literal

from django.conf import settings
from django.http import HttpResponse

COOKIE_NAMES = {
    "member": "__Host-mbr_sid",
    "admin": "__Host-adm_sid",
    "platform": "__Host-plt_sid",
}

CSRF_COOKIE_NAME = "XSRF-TOKEN"

# 24 hours default absolute session lifetime
DEFAULT_ABSOLUTE_TIMEOUT_SECONDS = 86400


def generate_csrf_token() -> str:
    """Generates a cryptographically secure 256-bit URL-safe CSRF token."""
    return secrets.token_urlsafe(32)


def set_session_cookie(
    response: HttpResponse,
    raw_token: str,
    audience: str,
    max_age: int = DEFAULT_ABSOLUTE_TIMEOUT_SECONDS,
) -> None:
    """
    Sets audience-specific host-only session cookie per Decision D3:
    - __Host- prefix: Browser rejects if Domain is specified or Path is not '/'.
    - HttpOnly: Inaccessible to JavaScript (prevents XSS exfiltration).
    - Secure: Transmitted only over HTTPS.
    - SameSite: Lax for member and admin; Strict for platform control plane.
    """
    cookie_name = COOKIE_NAMES.get(audience)
    if not cookie_name:
        raise ValueError(f"Unknown session audience: '{audience}'")

    samesite: Literal["Lax", "Strict"] = "Strict" if audience == "platform" else "Lax"

    # __Host- prefixed cookies strictly require Secure=True per RFC 6265bis;
    # browsers silently drop __Host- cookies if Secure is omitted.
    secure = (
        True
        if cookie_name.startswith("__Host-")
        else bool(getattr(settings, "SESSION_COOKIE_SECURE", True))
    )

    response.set_cookie(
        key=cookie_name,
        value=raw_token,
        max_age=max_age,
        path="/",
        domain=None,  # Strictly NO domain attribute
        secure=secure,  # Mandatory for __Host- prefix
        httponly=True,  # Inaccessible to JS
        samesite=samesite,
    )


def delete_session_cookie(response: HttpResponse, audience: str) -> None:
    """Revokes session cookie in client browser."""
    cookie_name = COOKIE_NAMES.get(audience)
    if not cookie_name:
        return

    samesite: Literal["Lax", "Strict"] = "Strict" if audience == "platform" else "Lax"

    response.delete_cookie(
        key=cookie_name,
        path="/",
        domain=None,
        samesite=samesite,
    )


def set_csrf_cookie(response: HttpResponse, csrf_token: str) -> None:
    """
    Sets double-submit CSRF token readable by client JavaScript (HttpOnly=False).
    Angular HttpClient automatically reads XSRF-TOKEN and sends X-XSRF-TOKEN header.
    """
    secure = bool(getattr(settings, "CSRF_COOKIE_SECURE", True))
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=DEFAULT_ABSOLUTE_TIMEOUT_SECONDS,
        path="/",
        domain=None,
        secure=secure,
        httponly=False,  # Readable by JS for double-submit header
        samesite="Lax",
    )


def delete_csrf_cookie(response: HttpResponse) -> None:
    """Clears CSRF cookie."""
    response.delete_cookie(
        key=CSRF_COOKIE_NAME,
        path="/",
        domain=None,
        samesite="Lax",
    )
