"""Tenant-independent health probes for Kubernetes and container platforms."""

import hmac
import logging

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class LivenessCheckView(APIView):
    """Liveness probe: verifies process is alive and accepting connections."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Liveness Probe",
        description="Tenant-independent liveness health check returning 200 OK.",
        responses={200: dict},
    )
    def get(self, request: Request) -> Response:
        return Response({"status": "alive", "timestamp": "ok"}, status=status.HTTP_200_OK)


class ReadinessCheckView(APIView):
    """Readiness probe: verifies DB and Redis connections are functional."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Readiness Probe",
        description="Tenant-independent readiness probe verifying database and cache availability.",
        responses={200: dict, 503: dict},
    )
    def get(self, request: Request) -> Response:
        readiness: dict[str, str] = {}
        is_ready = True

        # Check PostgreSQL
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            readiness["database"] = "ok"
        except Exception as exc:
            logger.error("Database readiness check failed: %s", exc)
            readiness["database"] = f"error: {exc.__class__.__name__}"
            is_ready = False

        # Check Redis Cache
        try:
            cache.set("starehe_ready_ping", "pong", timeout=5)
            ping_result = cache.get("starehe_ready_ping")
            if ping_result == "pong":
                readiness["cache"] = "ok"
            else:
                readiness["cache"] = "unexpected_response"
                is_ready = False
        except Exception as exc:
            logger.error("Cache readiness check failed: %s", exc)
            readiness["cache"] = f"error: {exc.__class__.__name__}"
            is_ready = False

        http_status = status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE
        readiness["status"] = "ready" if is_ready else "degraded"

        # Check for internal probe secret header
        internal_secret = getattr(settings, "INTERNAL_PROBE_SECRET", "")
        caller_secret = request.META.get("HTTP_X_INTERNAL_SECRET", "")
        is_internal_caller = bool(
            internal_secret and hmac.compare_digest(str(caller_secret), internal_secret)
        )

        if not is_internal_caller:
            # External callers receive only status without infrastructure details
            return Response({"status": readiness["status"]}, status=http_status)

        return Response(readiness, status=http_status)
