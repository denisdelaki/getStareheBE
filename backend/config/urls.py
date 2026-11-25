"""Root URL configuration for getStarehe backend."""

from typing import Any

from django.conf import settings
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns: list[Any] = [
    # Health checks (tenant-independent)
    path("", include("core.health.urls")),
    # Authentication routes
    path("auth/", include("identity.urls")),
    # API v1 routes
    path("api/v1/", include("api.v1.urls")),
    # Inbound webhooks
    path("webhooks/payments/", include("payments.urls")),
]

if getattr(settings, "ENABLE_API_DOCS", False):
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
        path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    ]
