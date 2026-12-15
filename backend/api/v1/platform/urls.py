"""URL routing for platform administration endpoints."""

from django.urls import path

from api.v1.platform.views import (
    PlatformPlansListView,
    PlatformTenantAdminResetPasswordView,
    PlatformTenantCapabilitiesView,
    PlatformTenantDetailView,
    PlatformTenantsListView,
    PlatformTenantStatusView,
)

urlpatterns = [
    path("tenants", PlatformTenantsListView.as_view(), name="platform-tenants-list"),
    path(
        "tenants/<uuid:tenant_id>",
        PlatformTenantDetailView.as_view(),
        name="platform-tenant-detail",
    ),
    path(
        "tenants/<uuid:tenant_id>/status",
        PlatformTenantStatusView.as_view(),
        name="platform-tenant-status",
    ),
    path(
        "tenants/<uuid:tenant_id>/capabilities",
        PlatformTenantCapabilitiesView.as_view(),
        name="platform-tenant-capabilities",
    ),
    path(
        "tenants/<uuid:tenant_id>/admin-credentials/reset",
        PlatformTenantAdminResetPasswordView.as_view(),
        name="platform-tenant-admin-reset-password",
    ),
    path("plans", PlatformPlansListView.as_view(), name="platform-plans-list"),
]
