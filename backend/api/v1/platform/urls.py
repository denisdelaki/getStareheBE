"""URL routing for platform administration endpoints."""

from django.urls import path

from api.v1.platform.views import (
    PlatformPlansListView,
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
    path("plans", PlatformPlansListView.as_view(), name="platform-plans-list"),
]
