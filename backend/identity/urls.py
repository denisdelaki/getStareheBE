"""URL routing for Member, Admin, and Platform authentication endpoints."""

from django.urls import path

from identity.views import (
    AdminChangePasswordView,
    AdminLoginView,
    AdminLogoutView,
    AdminRefreshView,
    AdminSessionView,
    MemberLoginView,
    MemberLogoutView,
    MemberRefreshView,
    MemberRegisterView,
    MemberSessionView,
    MemberSocialCallbackView,
    MemberSocialExchangeView,
    MemberSocialStartView,
    PlatformLoginView,
    PlatformLogoutView,
    PlatformSessionView,
    StubAuthView,
)

urlpatterns = [
    # Member Authentication (AUTH-MEM-001..011)
    path("member/login", MemberLoginView.as_view(), name="auth-member-login"),
    path("member/register", MemberRegisterView.as_view(), name="auth-member-register"),
    path("member/logout", MemberLogoutView.as_view(), name="auth-member-logout"),
    path("member/session", MemberSessionView.as_view(), name="auth-member-session"),
    path("member/refresh", MemberRefreshView.as_view(), name="auth-member-refresh"),
    path("member/forgot-password", StubAuthView.as_view(), name="auth-member-forgot-password"),
    path("member/reset-password", StubAuthView.as_view(), name="auth-member-reset-password"),
    path("member/verify", StubAuthView.as_view(), name="auth-member-verify"),
    path("member/mfa", StubAuthView.as_view(), name="auth-member-mfa"),
    path("member/social/start", MemberSocialStartView.as_view(), name="auth-member-social-start"),
    path(
        "member/social/exchange",
        MemberSocialExchangeView.as_view(),
        name="auth-member-social-exchange",
    ),
    path(
        "member/social/callback/<str:provider>",
        MemberSocialCallbackView.as_view(),
        name="auth-member-social-callback",
    ),
    path(
        "member/social/<str:provider>",
        MemberSocialStartView.as_view(),
        name="auth-member-social-provider",
    ),
    # Admin Authentication (AUTH-ADM-001..005)
    path("admin/login", AdminLoginView.as_view(), name="auth-admin-login"),
    path("admin/logout", AdminLogoutView.as_view(), name="auth-admin-logout"),
    path("admin/session", AdminSessionView.as_view(), name="auth-admin-session"),
    path("admin/refresh", AdminRefreshView.as_view(), name="auth-admin-refresh"),
    path(
        "admin/change-password",
        AdminChangePasswordView.as_view(),
        name="auth-admin-change-password",
    ),
    path("admin/mfa", StubAuthView.as_view(), name="auth-admin-mfa"),
    # Platform Authentication (AUTH-PLT-001..005)
    path("platform/login", PlatformLoginView.as_view(), name="auth-platform-login"),
    path("platform/logout", PlatformLogoutView.as_view(), name="auth-platform-logout"),
    path("platform/session", PlatformSessionView.as_view(), name="auth-platform-session"),
    path("platform/mfa", StubAuthView.as_view(), name="auth-platform-mfa"),
    path("platform/step-up", StubAuthView.as_view(), name="auth-platform-step-up"),
]
