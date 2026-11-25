"""Views for tenant admin operations (ADM-CAT-001)."""

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.admin.serializers import AdminRoomTypeSerializer
from catalog.selectors import list_admin_room_types
from core.errors.catalog import NotFoundError
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability, HasPermission, IsAudience
from identity.authentication import AdminSessionAuthentication


class AdminRoomTypesListView(APIView):
    """ADM-CAT-001: Staff view listing all room types across draft and published states."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
        HasPermission("catalog.view"),
    ]

    @extend_schema(
        summary="List Admin Room Types",
        responses={200: AdminRoomTypeSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        qs = list_admin_room_types(tenant_id)
        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = AdminRoomTypeSerializer(qs, many=True)
            return Response({"items": serializer.data, "nextCursor": None, "hasMore": False})

        serializer = AdminRoomTypeSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
