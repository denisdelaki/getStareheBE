"""Public tenant configuration and theme token views (PUB-TEN-001, PUB-TEN-002)."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.public.serializers import (
    PublicMenuCategorySerializer,
    PublicRoomDetailSerializer,
    PublicRoomListItemSerializer,
    PublicTenantConfigSerializer,
    PublicTenantThemeSerializer,
)
from catalog.selectors import (
    get_published_room_by_slug,
    list_published_rooms,
)
from core.errors.catalog import NotFoundError
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability
from core.sessions.cookie_helpers import generate_csrf_token, set_csrf_cookie
from core.tenancy.context import get_active_tenant_id
from dining.selectors import list_public_menu
from tenants.selectors import (
    get_tenant_config_payload,
    get_tenant_theme_payload,
)


class PublicTenantConfigView(APIView):
    """PUB-TEN-001: Fetches active tenant branding, URLs, business type & capabilities."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Get Public Tenant Configuration",
        responses={200: PublicTenantConfigSerializer, 404: dict},
    )
    def get(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        payload = get_tenant_config_payload(str(tenant_id))
        if not payload:
            raise NotFoundError("Tenant configuration not found.")

        serializer = PublicTenantConfigSerializer(payload)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        # CDN cacheable for 300 seconds; vary by Host and Accept-Encoding
        response["Cache-Control"] = "public, max-age=300"
        response["Vary"] = "Host, Accept-Encoding"
        # Bootstrap CSRF double-submit cookie for public visitors before login/register
        set_csrf_cookie(response, generate_csrf_token())
        return response


class PublicTenantThemeView(APIView):
    """PUB-TEN-002: Fetches tenant runtime CSS variables & typography tokens."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Get Public Tenant Theme Tokens",
        responses={200: PublicTenantThemeSerializer, 404: dict},
    )
    def get(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        payload = get_tenant_theme_payload(str(tenant_id))
        if not payload:
            raise NotFoundError("Tenant theme not found.")

        serializer = PublicTenantThemeSerializer(payload)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        # CDN cacheable for 3600 seconds; vary by Host and Accept-Encoding
        response["Cache-Control"] = "public, max-age=3600"
        response["Vary"] = "Host, Accept-Encoding"
        return response


class PublicRoomsListView(APIView):
    """PUB-CAT-001: List published room types with basic specs and starting rates."""

    permission_classes = [HasCapability("lodging")]
    authentication_classes = []

    @extend_schema(
        summary="List Published Rooms",
        responses={200: PublicRoomListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        qs = list_published_rooms(tenant_id)
        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = PublicRoomListItemSerializer(qs, many=True)
            empty_res = Response({"items": serializer.data, "nextCursor": None, "hasMore": False})
            empty_res["Vary"] = "Host, Accept-Encoding"
            return empty_res

        serializer = PublicRoomListItemSerializer(page, many=True)
        response = paginator.get_paginated_response(serializer.data)
        response["Cache-Control"] = "public, max-age=120"
        response["Vary"] = "Host, Accept-Encoding"
        return response


class PublicRoomDetailView(APIView):
    """PUB-CAT-003: Fetch full room details, amenities, gallery, and policies."""

    permission_classes = [HasCapability("lodging")]
    authentication_classes = []

    @extend_schema(
        summary="Get Public Room Details",
        responses={200: PublicRoomDetailSerializer, 404: dict},
    )
    def get(self, request: Request, slug: str) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        room = get_published_room_by_slug(tenant_id, slug)
        if not room:
            raise NotFoundError(f"Room with slug '{slug}' not found.")

        serializer = PublicRoomDetailSerializer(room)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = room.get_etag()
        response["Cache-Control"] = "public, max-age=300"
        response["Vary"] = "Host, Accept-Encoding"
        return response


class PublicDiningMenuView(APIView):
    """PUB-DIN-001: Fetch culinary menu items grouped by category with dietary tags."""

    permission_classes = [HasCapability("dining")]
    authentication_classes = []

    @extend_schema(
        summary="Get Public Dining Menu",
        responses={200: PublicMenuCategorySerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        menu_data = list_public_menu(tenant_id)
        serializer = PublicMenuCategorySerializer(menu_data, many=True)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        # CDN cacheable 60s per inventory spec with Host Vary
        response["Cache-Control"] = "public, max-age=60"
        response["Vary"] = "Host, Accept-Encoding"
        return response
