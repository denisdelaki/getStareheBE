"""Audience-specific DRF Authentication classes reading only their respective __Host- cookies."""

from typing import Any

from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

from core.tenancy.context import set_active_tenant_id, set_active_user_context
from core.tenancy.rls import set_db_tenant_context
from identity.models import Session, User
from identity.services import validate_session

COOKIE_MBR = "__Host-mbr_sid"
COOKIE_ADM = "__Host-adm_sid"
COOKIE_PLT = "__Host-plt_sid"


class MemberSessionAuthentication(BaseAuthentication):
    """
    Authenticates guest members:
    - Reads ONLY '__Host-mbr_sid'.
    - Validates that the session belongs to the current Host's tenant.
    - If session belongs to another tenant, revokes session and raises AuthenticationFailed.
    """

    def authenticate(self, request: Request) -> tuple[User, Session] | None:
        raw_token = request.COOKIES.get(COOKIE_MBR)
        if not raw_token:
            return None

        host_tenant_id = getattr(request._request, "tenant_id", None)
        session_hash = Session.hash_token(raw_token)
        session = (
            Session.objects.select_related("user", "tenant")
            .filter(session_key_hash=session_hash)
            .first()
        )

        if not session or not session.is_valid() or session.audience != "member":
            raise AuthenticationFailed("Invalid or expired member session.")

        if not host_tenant_id or str(session.tenant_id) != str(host_tenant_id):
            session.revoke()
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("TENANT_MISMATCH")

        session.extend_idle()
        user = session.user
        set_active_user_context(
            {
                "user_id": str(user.id),
                "audience": "member",
                "tenant_id": str(user.tenant_id) if user.tenant_id else None,
            }
        )
        return user, session

    def authenticate_header(self, request: Request) -> str:
        return 'Cookie realm="starehe"'


class AdminSessionAuthentication(BaseAuthentication):
    """
    Authenticates hotel/restaurant staff:
    - Reads ONLY '__Host-adm_sid'.
    - Derives the staff member's authoritative tenant from the session claims.
    """

    def authenticate(self, request: Request) -> tuple[User, Session] | None:
        raw_token = request.COOKIES.get(COOKIE_ADM)
        if not raw_token:
            return None

        result = validate_session(raw_token, audience="admin")
        if not result:
            raise AuthenticationFailed("Invalid or expired staff admin session.")

        user, session = result
        host_tenant_id = getattr(request._request, "tenant_id", None)
        if host_tenant_id and session.tenant_id and str(session.tenant_id) != str(host_tenant_id):
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("TENANT_MISMATCH")

        # Bind authoritative staff tenant to request context and database RLS
        if session.tenant_id:
            set_active_tenant_id(str(session.tenant_id))
            set_db_tenant_context(str(session.tenant_id))

        set_active_user_context(
            {
                "user_id": str(user.id),
                "audience": "admin",
                "tenant_id": str(session.tenant_id) if session.tenant_id else None,
            }
        )
        return user, session

    def authenticate_header(self, request: Request) -> str:
        return 'Cookie realm="starehe"'


class PlatformSessionAuthentication(BaseAuthentication):
    """
    Authenticates platform super-administrators:
    - Reads ONLY '__Host-plt_sid'.
    - Platform staff manage all tenants via explicit {tenant_id} path parameters.
    """

    def authenticate(self, request: Request) -> tuple[User, Session] | None:
        raw_token = request.COOKIES.get(COOKIE_PLT)
        if not raw_token:
            return None

        result = validate_session(raw_token, audience="platform")
        if not result:
            raise AuthenticationFailed("Invalid or expired platform super-admin session.")

        user, session = result
        set_active_user_context(
            {
                "user_id": str(user.id),
                "audience": "platform",
                "tenant_id": None,
            }
        )
        return user, session

    def authenticate_header(self, request: Request) -> str:
        return 'Cookie realm="starehe"'


class MemberSessionScheme(OpenApiAuthenticationExtension):
    target_class = "identity.authentication.MemberSessionAuthentication"
    name = "MemberSessionCookie"

    def get_security_requirement(self, auto_schema: Any) -> dict[str, list[str]]:
        return {self.name: []}

    def get_security_definition(self, auto_schema: Any) -> dict[str, str]:
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": COOKIE_MBR,
            "description": "Host-only session cookie for guest members (__Host-mbr_sid).",
        }


class AdminSessionScheme(OpenApiAuthenticationExtension):
    target_class = "identity.authentication.AdminSessionAuthentication"
    name = "AdminSessionCookie"

    def get_security_requirement(self, auto_schema: Any) -> dict[str, list[str]]:
        return {self.name: []}

    def get_security_definition(self, auto_schema: Any) -> dict[str, str]:
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": COOKIE_ADM,
            "description": "Host-only session cookie for staff administrators (__Host-adm_sid).",
        }


class PlatformSessionScheme(OpenApiAuthenticationExtension):
    target_class = "identity.authentication.PlatformSessionAuthentication"
    name = "PlatformSessionCookie"

    def get_security_requirement(self, auto_schema: Any) -> dict[str, list[str]]:
        return {self.name: []}

    def get_security_definition(self, auto_schema: Any) -> dict[str, str]:
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": COOKIE_PLT,
            "description": "Host-only session cookie for platform administrators (__Host-plt_sid).",
        }
