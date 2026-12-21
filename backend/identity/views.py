"""Authentication views for Member, Admin, and Platform audiences."""

from typing import Any

from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.sessions.cookie_helpers import (
    COOKIE_NAMES,
    CSRF_COOKIE_NAME,
    delete_csrf_cookie,
    delete_session_cookie,
    generate_csrf_token,
    set_csrf_cookie,
    set_session_cookie,
)
from core.tenancy.context import get_active_trace_id
from identity.authentication import (
    AdminSessionAuthentication,
    MemberSessionAuthentication,
    PlatformSessionAuthentication,
)
from identity.models import User
from identity.serializers import (
    AuthSessionResponseSerializer,
    ChangePasswordRequestSerializer,
    LoginRequestSerializer,
    MemberRegisterRequestSerializer,
    SocialExchangeSerializer,
    SocialStartResponseSerializer,
    SocialStartSerializer,
)
from identity.services import (
    change_user_password,
    check_rate_limit,
    create_session,
    dummy_password_check,
    is_temp_password_expired,
    record_failed_attempt,
    reset_rate_limit,
    revoke_session_by_token,
    verify_password,
)
from identity.social import (
    SUPPORTED_SOCIAL_PROVIDERS,
    SocialAuthError,
    build_member_portal_url,
    consume_social_grant,
    consume_social_state,
    create_social_authorization,
    create_social_grant,
    exchange_provider_code,
    resolve_trusted_frontend_origin,
)
from tenants.models import Tenant


def _invalid_credentials_response() -> Response:
    trace_id = get_active_trace_id() or "unknown_trace"
    return Response(
        {
            "error": {
                "code": "INVALID_CREDENTIALS",
                "message": "We couldn't sign you in with those details.",
                "fields": [],
                "traceId": trace_id,
            }
        },
        status=status.HTTP_401_UNAUTHORIZED,
    )


def _temp_password_expired_response() -> Response:
    trace_id = get_active_trace_id() or "unknown_trace"
    return Response(
        {
            "error": {
                "code": "TEMP_PASSWORD_EXPIRED",
                "message": (
                    "Your temporary password has expired after 1 hour. "
                    "Please contact your administrator to reset your password."
                ),
                "fields": [],
                "traceId": trace_id,
            }
        },
        status=status.HTTP_401_UNAUTHORIZED,
    )


def _rate_limited_response(retry_after: int) -> Response:
    trace_id = get_active_trace_id() or "unknown_trace"
    return Response(
        {
            "error": {
                "code": "RATE_LIMITED",
                "message": "Too many login attempts. Please try again later.",
                "retryAfter": retry_after,
                "traceId": trace_id,
            }
        },
        status=status.HTTP_429_TOO_MANY_REQUESTS,
    )


def _not_implemented_stub(endpoint_name: str) -> Response:
    trace_id = get_active_trace_id() or "unknown_trace"
    return Response(
        {
            "error": {
                "code": "NOT_IMPLEMENTED",
                "message": f"Endpoint '{endpoint_name}' is planned for subsequent phase.",
                "traceId": trace_id,
            }
        },
        status=status.HTTP_501_NOT_IMPLEMENTED,
    )


# ---------------------------------------------------------------------------
# Member Auth Views
# ---------------------------------------------------------------------------


class MemberLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Member Login",
        request=LoginRequestSerializer,
        responses={200: AuthSessionResponseSerializer, 401: dict, 429: dict},
    )
    def post(self, request: Request) -> Response:
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        identifier = serializer.validated_data["identifier"].strip().lower()
        password = serializer.validated_data["password"]
        tenant_id = getattr(request._request, "tenant_id", None)
        ip = request.META.get("REMOTE_ADDR", "")

        rate_limit_key = f"member:{tenant_id}:{identifier}:{ip}"
        is_limited, retry_after = check_rate_limit(rate_limit_key)
        if is_limited:
            return _rate_limited_response(retry_after)

        user = (
            User.objects.filter(
                tenant_id=tenant_id,
                audience="member",
                email=identifier,
                is_active=True,
            ).first()
            if tenant_id
            else None
        )

        if not user or not user.password:
            dummy_password_check()
            record_failed_attempt(rate_limit_key)
            return _invalid_credentials_response()

        if not verify_password(password, user.password):
            record_failed_attempt(rate_limit_key)
            return _invalid_credentials_response()

        reset_rate_limit(rate_limit_key)
        session, raw_token, csrf_token = create_session(
            user, audience="member", request=request._request
        )

        response_data = {
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "phone": user.phone,
                "audience": user.audience,
                "tenant_id": user.tenant_id,
            },
            "idle_expires_at": session.idle_expires_at,
            "absolute_expires_at": session.absolute_expires_at,
        }
        res = Response(response_data, status=status.HTTP_200_OK)
        set_session_cookie(res, raw_token, audience="member")
        set_csrf_cookie(res, csrf_token)
        return res


class MemberRegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Member Registration",
        request=MemberRegisterRequestSerializer,
        responses={201: AuthSessionResponseSerializer, 409: dict},
    )
    def post(self, request: Request) -> Response:
        serializer = MemberRegisterRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        tenant_id = getattr(request._request, "tenant_id", None)
        if not tenant_id:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Tenant not resolved for host."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        data = serializer.validated_data
        email = data["email"].strip().lower()

        # Check existing member in same tenant - prevent account enumeration
        existing_user = User.objects.filter(
            tenant_id=tenant_id, audience="member", email=email
        ).first()
        if existing_user:
            # Timing equalization: execute full Argon2id hashing so request duration matches
            from identity.services import hash_password

            hash_password(data["password"])
            # Enqueue security alert via transactional outbox to notify legitimate owner
            from core.outbox.services import enqueue_outbox_message

            enqueue_outbox_message(
                event_type="security.registration_attempt_existing_account",
                payload={
                    "tenant_id": str(tenant_id),
                    "email": email,
                    "attempt_ip": request.META.get("REMOTE_ADDR", ""),
                },
            )
            # Return identical generic 201 response to prevent user enumeration
            generic_response_data = {
                "status": "received",
                "message": (
                    "If this email address is not already registered, an account has been created "
                    "and a confirmation email has been sent."
                ),
            }
            res = Response(generic_response_data, status=status.HTTP_201_CREATED)
            from core.sessions.cookie_helpers import generate_csrf_token

            set_csrf_cookie(res, generate_csrf_token())
            return res

        tenant = Tenant.objects.get(id=tenant_id)
        from identity.services import hash_password

        try:
            user = User.objects.create(
                email=email,
                password=hash_password(data["password"]),
                audience="member",
                tenant=tenant,
                first_name=data["first_name"],
                last_name=data["last_name"],
                phone=data.get("phone") or None,
            )
        except IntegrityError:
            # Race condition on concurrent duplicate register: still return generic 201
            generic_response_data = {
                "status": "received",
                "message": (
                    "If this email address is not already registered, an account has been created "
                    "and a confirmation email has been sent."
                ),
            }
            res = Response(generic_response_data, status=status.HTTP_201_CREATED)
            from core.sessions.cookie_helpers import generate_csrf_token

            set_csrf_cookie(res, generate_csrf_token())
            return res

        from core.outbox.services import enqueue_outbox_message

        enqueue_outbox_message(
            event_type="member.registered",
            payload={
                "user_id": str(user.id),
                "tenant_id": str(tenant_id),
                "email": user.email,
                "first_name": user.first_name,
            },
        )

        generic_response_data = {
            "status": "received",
            "message": (
                "If this email address is not already registered, an account has been created "
                "and a confirmation email has been sent."
            ),
        }
        res = Response(generic_response_data, status=status.HTTP_201_CREATED)
        from core.sessions.cookie_helpers import generate_csrf_token

        set_csrf_cookie(res, generate_csrf_token())
        return res


@extend_schema(request=None, responses={204: None})
class MemberLogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        cookie_name = COOKIE_NAMES["member"]
        raw_token = request.COOKIES.get(cookie_name)
        if raw_token:
            revoke_session_by_token(raw_token)

        res = Response(status=status.HTTP_204_NO_CONTENT)
        delete_session_cookie(res, audience="member")
        delete_csrf_cookie(res)
        return res


class _CsrfBootstrapSessionView(APIView):
    """Base session view that bootstraps XSRF-TOKEN on GET (both 200 and unauthenticated 401)."""

    def finalize_response(
        self, request: Request, response: Response, *args: Any, **kwargs: Any
    ) -> Response:
        response = super().finalize_response(request, response, *args, **kwargs)
        if (
            request.method == "GET"
            and response.status_code in (status.HTTP_200_OK, status.HTTP_401_UNAUTHORIZED)
            and CSRF_COOKIE_NAME not in response.cookies
        ):
            set_csrf_cookie(
                response,
                request.COOKIES.get(CSRF_COOKIE_NAME) or generate_csrf_token(),
            )
        return response


@extend_schema(responses={200: AuthSessionResponseSerializer})
class MemberSessionView(_CsrfBootstrapSessionView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [MemberSessionAuthentication]

    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return _invalid_credentials_response()

        session = getattr(request, "auth", None)
        res = Response(
            {
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "phone": user.phone,
                    "audience": user.audience,
                    "tenant_id": user.tenant_id,
                },
                "idle_expires_at": session.idle_expires_at if session else None,
                "absolute_expires_at": session.absolute_expires_at if session else None,
            },
            status=status.HTTP_200_OK,
        )
        if session:
            set_csrf_cookie(res, request.COOKIES.get(CSRF_COOKIE_NAME) or generate_csrf_token())
        return res


@extend_schema(request=None, responses={200: dict})
class MemberRefreshView(APIView):
    """Session Extension: extends sliding idle timeout."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        session = getattr(request, "auth", None)
        if session:
            session.extend_idle()
            return Response(
                {"status": "extended", "idle_expires_at": session.idle_expires_at},
                status=status.HTTP_200_OK,
            )
        return _invalid_credentials_response()


# ---------------------------------------------------------------------------
# Admin Auth Views
# ---------------------------------------------------------------------------


@extend_schema(
    request=LoginRequestSerializer,
    responses={200: AuthSessionResponseSerializer},
)
class AdminLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request: Request) -> Response:
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        identifier = serializer.validated_data["identifier"].strip().lower()
        password = serializer.validated_data["password"]
        ip = request.META.get("REMOTE_ADDR", "")

        rate_limit_key = f"admin:{identifier}:{ip}"
        is_limited, retry_after = check_rate_limit(rate_limit_key)
        if is_limited:
            return _rate_limited_response(retry_after)

        tenant_id = getattr(request._request, "tenant_id", None)
        admin_qs = User.objects.filter(audience="admin", email=identifier, is_active=True)
        user = admin_qs.filter(tenant_id=tenant_id).first() if tenant_id else admin_qs.first()

        if not user or not user.password:
            dummy_password_check()
            record_failed_attempt(rate_limit_key)
            return _invalid_credentials_response()

        if not verify_password(password, user.password):
            record_failed_attempt(rate_limit_key)
            return _invalid_credentials_response()

        if is_temp_password_expired(user):
            return _temp_password_expired_response()

        reset_rate_limit(rate_limit_key)
        session, raw_token, csrf_token = create_session(
            user, audience="admin", request=request._request
        )

        response_data = {
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "audience": user.audience,
                "role": user.role,
                "tenant_id": user.tenant_id,
                "must_change_password": user.must_change_password,
                "mustChangePassword": user.must_change_password,
            },
            "idle_expires_at": session.idle_expires_at,
            "absolute_expires_at": session.absolute_expires_at,
        }
        res = Response(response_data, status=status.HTTP_200_OK)
        set_session_cookie(res, raw_token, audience="admin")
        set_csrf_cookie(res, csrf_token)
        return res


@extend_schema(request=None, responses={204: None})
class AdminLogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        cookie_name = COOKIE_NAMES["admin"]
        raw_token = request.COOKIES.get(cookie_name)
        if raw_token:
            revoke_session_by_token(raw_token)

        res = Response(status=status.HTTP_204_NO_CONTENT)
        delete_session_cookie(res, audience="admin")
        delete_csrf_cookie(res)
        return res


@extend_schema(responses={200: AuthSessionResponseSerializer})
class AdminSessionView(_CsrfBootstrapSessionView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [AdminSessionAuthentication]

    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return _invalid_credentials_response()

        session = getattr(request, "auth", None)
        res = Response(
            {
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "audience": user.audience,
                    "role": user.role,
                    "tenant_id": user.tenant_id,
                    "must_change_password": user.must_change_password,
                    "mustChangePassword": user.must_change_password,
                },
                "idle_expires_at": session.idle_expires_at if session else None,
                "absolute_expires_at": session.absolute_expires_at if session else None,
            },
            status=status.HTTP_200_OK,
        )
        if session:
            set_csrf_cookie(res, request.COOKIES.get(CSRF_COOKIE_NAME) or generate_csrf_token())
        return res


@extend_schema(request=None, responses={200: dict})
class AdminRefreshView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        session = getattr(request, "auth", None)
        if session:
            session.extend_idle()
            return Response(
                {"status": "extended", "idle_expires_at": session.idle_expires_at},
                status=status.HTTP_200_OK,
            )
        return _invalid_credentials_response()


@extend_schema(
    summary="Change Admin/Employee Password",
    request=ChangePasswordRequestSerializer,
    responses={200: dict, 400: dict, 401: dict},
)
class AdminChangePasswordView(APIView):
    """AUTH-ADM-006: Completes forced first-login or voluntary staff password change."""

    permission_classes = [IsAuthenticated]
    authentication_classes = [AdminSessionAuthentication]

    def post(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return _invalid_credentials_response()

        serializer = ChangePasswordRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        updated_user = change_user_password(
            user=user,
            current_password=data["resolved_current"],
            new_password=data["resolved_new"],
        )

        return Response(
            {
                "status": "password_changed",
                "user": {
                    "id": updated_user.id,
                    "email": updated_user.email,
                    "first_name": updated_user.first_name,
                    "last_name": updated_user.last_name,
                    "audience": updated_user.audience,
                    "role": updated_user.role,
                    "tenant_id": updated_user.tenant_id,
                    "must_change_password": updated_user.must_change_password,
                    "mustChangePassword": updated_user.must_change_password,
                },
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------------
# Platform Auth Views
# ---------------------------------------------------------------------------


@extend_schema(
    request=LoginRequestSerializer,
    responses={200: AuthSessionResponseSerializer},
)
class PlatformLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request: Request) -> Response:
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        identifier = serializer.validated_data["identifier"].strip().lower()
        password = serializer.validated_data["password"]
        ip = request.META.get("REMOTE_ADDR", "")

        rate_limit_key = f"platform:{identifier}:{ip}"
        is_limited, retry_after = check_rate_limit(rate_limit_key)
        if is_limited:
            return _rate_limited_response(retry_after)

        user = User.objects.filter(audience="platform", email=identifier, is_active=True).first()

        if not user or not user.password:
            dummy_password_check()
            record_failed_attempt(rate_limit_key)
            return _invalid_credentials_response()

        if not verify_password(password, user.password):
            record_failed_attempt(rate_limit_key)
            return _invalid_credentials_response()

        reset_rate_limit(rate_limit_key)
        session, raw_token, csrf_token = create_session(
            user, audience="platform", request=request._request
        )

        response_data = {
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "audience": "platform",
            },
            "idle_expires_at": session.idle_expires_at,
            "absolute_expires_at": session.absolute_expires_at,
        }
        res = Response(response_data, status=status.HTTP_200_OK)
        set_session_cookie(res, raw_token, audience="platform")
        set_csrf_cookie(res, csrf_token)
        return res


@extend_schema(request=None, responses={204: None})
class PlatformLogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        cookie_name = COOKIE_NAMES["platform"]
        raw_token = request.COOKIES.get(cookie_name)
        if raw_token:
            revoke_session_by_token(raw_token)

        res = Response(status=status.HTTP_204_NO_CONTENT)
        delete_session_cookie(res, audience="platform")
        delete_csrf_cookie(res)
        return res


@extend_schema(responses={200: AuthSessionResponseSerializer})
class PlatformSessionView(_CsrfBootstrapSessionView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [PlatformSessionAuthentication]

    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return _invalid_credentials_response()

        session = getattr(request, "auth", None)
        res = Response(
            {
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "audience": "platform",
                },
                "idle_expires_at": session.idle_expires_at if session else None,
                "absolute_expires_at": session.absolute_expires_at if session else None,
            },
            status=status.HTTP_200_OK,
        )
        if session:
            set_csrf_cookie(res, request.COOKIES.get(CSRF_COOKIE_NAME) or generate_csrf_token())
        return res


# ---------------------------------------------------------------------------
# Member Social OAuth (Google / Apple)
# ---------------------------------------------------------------------------


def _social_error_response(exc: SocialAuthError) -> Response:
    return Response(
        {
            "error": {
                "code": exc.code,
                "message": exc.message,
                "fields": [],
                "traceId": get_active_trace_id(),
            }
        },
        status=exc.status_code,
    )


class MemberSocialStartView(APIView):
    """Initiates Google or Apple OAuth login/registration for a tenant member."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={302: None, 503: dict})
    def get(self, request: Request, provider: str | None = None) -> HttpResponse:
        resolved_provider = (provider or request.GET.get("provider") or "").strip().lower()
        return_url = request.GET.get("returnUrl")
        tenant_id = getattr(request._request, "tenant_id", None)
        if not tenant_id:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Tenant not resolved for host."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        frontend_origin = resolve_trusted_frontend_origin(request._request, str(tenant_id))
        wants_json = "application/json" in (request.headers.get("Accept") or "")

        try:
            auth_url = create_social_authorization(
                provider=resolved_provider,
                tenant_id=str(tenant_id),
                frontend_origin=frontend_origin,
                return_url=return_url,
            )
        except SocialAuthError as exc:
            if wants_json:
                return _social_error_response(exc)
            error_slug = (
                "provider_not_configured"
                if exc.code == "PROVIDER_NOT_CONFIGURED"
                else "social_auth_failed"
            )
            login_url = build_member_portal_url(
                frontend_origin,
                str(tenant_id),
                "/login",
                {"error": error_slug, "provider": resolved_provider},
            )
            return HttpResponseRedirect(login_url)

        return HttpResponseRedirect(auth_url)

    @extend_schema(
        request=SocialStartSerializer,
        responses={200: SocialStartResponseSerializer, 503: dict},
    )
    def post(self, request: Request, provider: str | None = None) -> Response:
        tenant_id = getattr(request._request, "tenant_id", None)
        if not tenant_id:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Tenant not resolved for host."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        data = dict(request.data) if isinstance(request.data, dict) else {}
        if provider and "provider" not in data:
            data["provider"] = provider
        serializer = SocialStartSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        resolved_provider = serializer.validated_data["provider"]
        frontend_origin = resolve_trusted_frontend_origin(request._request, str(tenant_id))

        try:
            auth_url = create_social_authorization(
                provider=resolved_provider,
                tenant_id=str(tenant_id),
                frontend_origin=frontend_origin,
                return_url=serializer.validated_data.get("returnUrl"),
            )
        except SocialAuthError as exc:
            return _social_error_response(exc)

        return Response(
            {"provider": resolved_provider, "authorizationUrl": auth_url},
            status=status.HTTP_200_OK,
        )


class MemberSocialCallbackView(APIView):
    """Handles OAuth callback from Google (GET) or Apple (POST form_post)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(exclude=True)
    def get(self, request: Request, provider: str) -> HttpResponse:
        return self._handle_callback(request, provider.strip().lower(), request.GET)

    @extend_schema(exclude=True)
    def post(self, request: Request, provider: str) -> HttpResponse:
        params = request.POST or request.data
        return self._handle_callback(request, provider.strip().lower(), params)

    def _handle_callback(self, request: Request, provider: str, params: Any) -> HttpResponse:
        if provider not in SUPPORTED_SOCIAL_PROVIDERS:
            return Response(
                {"error": {"code": "INVALID_PROVIDER", "message": "Unsupported social provider."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_state = str(params.get("state") or "")
        provider_error = str(params.get("error") or "").strip()

        try:
            state_payload = consume_social_state(raw_state, provider)
        except SocialAuthError as exc:
            return _social_error_response(exc)

        tenant_id = str(state_payload["tenant_id"])
        frontend_origin = str(state_payload["frontend_origin"])
        return_url = str(state_payload.get("return_url") or "/")

        if provider_error:
            err_code = (
                "social_cancelled"
                if provider_error in {"access_denied", "user_cancelled_authorize"}
                else "social_auth_failed"
            )
            return HttpResponseRedirect(
                build_member_portal_url(
                    frontend_origin,
                    tenant_id,
                    "/login",
                    {"error": err_code, "provider": provider},
                )
            )

        try:
            identity = exchange_provider_code(
                provider=provider,
                code=str(params.get("code") or ""),
                state_payload=state_payload,
                apple_user_json=params.get("user"),
            )
        except SocialAuthError as exc:
            err_code = (
                "email_not_verified" if exc.code == "EMAIL_NOT_VERIFIED" else "social_auth_failed"
            )
            return HttpResponseRedirect(
                build_member_portal_url(
                    frontend_origin,
                    tenant_id,
                    "/login",
                    {"error": err_code, "provider": provider},
                )
            )

        grant_code = create_social_grant(tenant_id=tenant_id, identity=identity)
        callback_url = build_member_portal_url(
            frontend_origin,
            tenant_id,
            "/auth/callback",
            {"grantCode": grant_code, "returnUrl": return_url},
        )
        return HttpResponseRedirect(callback_url)


class MemberSocialExchangeView(APIView):
    """Exchanges a short-lived tenant-bound social grant code for a member cookie session."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        request=SocialExchangeSerializer,
        responses={200: AuthSessionResponseSerializer, 401: dict, 403: dict},
    )
    def post(self, request: Request) -> Response:
        tenant_id = getattr(request._request, "tenant_id", None)
        if not tenant_id:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Tenant not resolved for host."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = SocialExchangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            identity = consume_social_grant(
                grant_code=serializer.validated_data["resolved_grant"],
                tenant_id=str(tenant_id),
            )
        except SocialAuthError as exc:
            return _social_error_response(exc)

        tenant = Tenant.objects.filter(id=tenant_id).first()
        if not tenant:
            return Response(
                {"error": {"code": "NOT_FOUND", "message": "Tenant not found."}},
                status=status.HTTP_404_NOT_FOUND,
            )

        user = User.objects.filter(
            tenant_id=tenant_id, audience="member", email=identity.email
        ).first()

        if user is None:
            try:
                user = User.objects.create_user(
                    email=identity.email,
                    password=None,
                    audience="member",
                    tenant=tenant,
                    first_name=identity.first_name or "Member",
                    last_name=identity.last_name,
                    is_email_verified=identity.email_verified,
                )
            except IntegrityError:
                user = User.objects.filter(
                    tenant_id=tenant_id, audience="member", email=identity.email
                ).first()
            else:
                from core.outbox.services import enqueue_outbox_message

                enqueue_outbox_message(
                    event_type="member.registered",
                    payload={
                        "user_id": str(user.id),
                        "tenant_id": str(tenant_id),
                        "email": user.email,
                        "first_name": user.first_name,
                        "provider": identity.provider,
                    },
                )

        if not user or not user.is_active:
            return _invalid_credentials_response()

        if identity.email_verified and not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified", "updated_at"])

        session, raw_token, csrf_token = create_session(
            user, audience="member", request=request._request
        )
        response_data = {
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "phone": user.phone,
                "audience": user.audience,
                "tenant_id": user.tenant_id,
            },
            "idle_expires_at": session.idle_expires_at,
            "absolute_expires_at": session.absolute_expires_at,
        }
        res = Response(response_data, status=status.HTTP_200_OK)
        set_session_cookie(res, raw_token, audience="member")
        set_csrf_cookie(res, csrf_token)
        return res


# ---------------------------------------------------------------------------
# Deferred Endpoint Stubs (Return 501 with Standard Error Shape)
# ---------------------------------------------------------------------------


@extend_schema(exclude=True)
class StubAuthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return _not_implemented_stub(self.__class__.__name__)

    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        return _not_implemented_stub(self.__class__.__name__)
