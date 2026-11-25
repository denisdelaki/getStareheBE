"""Health probe URL routes."""

from django.urls import path

from core.health.views import LivenessCheckView, ReadinessCheckView

urlpatterns = [
    path("healthz", LivenessCheckView.as_view(), name="liveness-check"),
    path("readyz", ReadinessCheckView.as_view(), name="readiness-check"),
]
