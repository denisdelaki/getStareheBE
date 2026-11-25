"""Views for tenant admin operations (ADM-CAT-001)."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.admin.serializers import (
    AdminKitchenOrderSerializer,
    AdminKitchenOrderStatusUpdateSerializer,
    AdminMenuItemCreateUpdateSerializer,
    AdminMenuItemSerializer,
    AdminRoomCreateSerializer,
    AdminRoomListItemSerializer,
    AdminRoomStatusUpdateSerializer,
    AdminRoomTypeSerializer,
)
from catalog.selectors import (
    get_room_by_number,
    list_admin_room_types,
    list_admin_rooms,
)
from catalog.services import create_room, update_room_status
from core.concurrency.optimistic import check_optimistic_concurrency
from core.errors.catalog import NotFoundError
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability, HasPermission, IsAudience
from dining.selectors import (
    get_kitchen_order_by_id,
    get_menu_item_by_id,
    list_admin_menu_items,
    list_kitchen_orders,
)
from dining.services import (
    create_menu_item,
    update_kitchen_order_status,
    update_menu_item,
)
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


class AdminRoomsInventoryView(APIView):
    """ADM-ROM-001 & ADM-ROM-002: List and create physical room units in property inventory."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
    ]

    @extend_schema(
        summary="List Admin Room Inventory",
        responses={200: AdminRoomListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        status_filter = request.query_params.get("status")
        room_type_id = request.query_params.get("roomTypeId")
        qs = list_admin_rooms(
            tenant_id,
            status_filter=status_filter,
            room_type_id=room_type_id,
        )

        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = AdminRoomListItemSerializer(qs, many=True)
            return Response({"items": serializer.data, "nextCursor": None, "hasMore": False})

        serializer = AdminRoomListItemSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        summary="Create Admin Room Unit",
        request=AdminRoomCreateSerializer,
        responses={201: AdminRoomListItemSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        serializer = AdminRoomCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor_id = str(request.user.id)
        room = create_room(
            tenant_id=tenant_id,
            data=serializer.validated_data,
            actor_id=actor_id,
        )

        out_serializer = AdminRoomListItemSerializer(room)
        res = Response(out_serializer.data, status=status.HTTP_201_CREATED)
        res["ETag"] = room.get_etag()
        return res


class AdminRoomStatusUpdateView(APIView):
    """ADM-ROM-003: Update room housekeeping status with optimistic concurrency (If-Match)."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
    ]

    @extend_schema(
        summary="Update Room Housekeeping Status",
        request=AdminRoomStatusUpdateSerializer,
        responses={200: AdminRoomListItemSerializer},
    )
    def patch(self, request: Request, roomNumber: str) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        room = get_room_by_number(tenant_id, roomNumber)
        if not room:
            raise NotFoundError(f"Room '{roomNumber}' not found in property inventory.")

        # Enforce optimistic concurrency precondition (If-Match)
        check_optimistic_concurrency(room, request)

        serializer = AdminRoomStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor_id = str(request.user.id)
        updated_room = update_room_status(
            room=room,
            new_status=serializer.validated_data["status"],
            notes=serializer.validated_data.get("notes"),
            actor_id=actor_id,
        )

        out_serializer = AdminRoomListItemSerializer(updated_room)
        res = Response(out_serializer.data, status=status.HTTP_200_OK)
        res["ETag"] = updated_room.get_etag()
        return res


class AdminMenuItemsView(APIView):
    """ADM-MNU-001 & ADM-MNU-002: List and create menu dishes in dining catalog."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("dining"),
    ]

    @extend_schema(
        summary="List Admin Menu Items",
        responses={200: AdminMenuItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        station = request.query_params.get("station")
        category_id = request.query_params.get("categoryId")
        qs = list_admin_menu_items(tenant_id, station=station, category_id=category_id)

        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = AdminMenuItemSerializer(qs, many=True)
            return Response({"items": serializer.data, "nextCursor": None, "hasMore": False})

        serializer = AdminMenuItemSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        summary="Create Menu Item",
        request=AdminMenuItemCreateUpdateSerializer,
        responses={201: AdminMenuItemSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        serializer = AdminMenuItemCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor_id = str(request.user.id)
        item = create_menu_item(
            tenant_id=tenant_id,
            data=serializer.validated_data,
            actor_id=actor_id,
        )

        out_serializer = AdminMenuItemSerializer(item)
        res = Response(out_serializer.data, status=status.HTTP_201_CREATED)
        res["ETag"] = item.get_etag()
        return res


class AdminMenuItemDetailView(APIView):
    """ADM-MNU-003: Update dish details, price, recipe, allergens, or station."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("dining"),
    ]

    @extend_schema(
        summary="Update Menu Item",
        request=AdminMenuItemCreateUpdateSerializer,
        responses={200: AdminMenuItemSerializer},
    )
    def put(self, request: Request, id: str) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        item = get_menu_item_by_id(tenant_id, id)
        if not item:
            raise NotFoundError(f"Menu item '{id}' not found.")

        # Optimistic concurrency check (If-Match)
        check_optimistic_concurrency(item, request)

        serializer = AdminMenuItemCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor_id = str(request.user.id)
        updated_item = update_menu_item(
            item=item,
            data=serializer.validated_data,
            actor_id=actor_id,
        )

        out_serializer = AdminMenuItemSerializer(updated_item)
        res = Response(out_serializer.data, status=status.HTTP_200_OK)
        res["ETag"] = updated_item.get_etag()
        return res


class AdminKitchenOrdersView(APIView):
    """ADM-KIT-001: Staff Kitchen Kanban board listing active culinary orders."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("dining"),
        HasPermission("orders:read"),
    ]

    @extend_schema(
        summary="List Kitchen Kanban Orders",
        responses={200: AdminKitchenOrderSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        station = request.query_params.get("station")
        status_filter = request.query_params.get("status")
        qs = list_kitchen_orders(
            tenant_id,
            station=station,
            status_filter=status_filter,
        )

        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = AdminKitchenOrderSerializer(qs, many=True)
            return Response({"items": serializer.data, "nextCursor": None, "hasMore": False})

        serializer = AdminKitchenOrderSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminKitchenOrderStatusUpdateView(APIView):
    """ADM-KIT-002: Transition kitchen order status with fulfillment matrix validation."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("dining"),
        HasPermission("orders:write"),
    ]

    @extend_schema(
        summary="Update Kitchen Order Status",
        request=AdminKitchenOrderStatusUpdateSerializer,
        responses={200: AdminKitchenOrderSerializer},
    )
    def patch(self, request: Request, id: str) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        order = get_kitchen_order_by_id(tenant_id, id)
        if not order:
            raise NotFoundError(f"Kitchen order '{id}' not found.")

        # Optimistic concurrency check (If-Match)
        check_optimistic_concurrency(order, request)

        serializer = AdminKitchenOrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor_id = str(request.user.id)
        new_status = serializer.validated_data["status"]
        updated_order = update_kitchen_order_status(
            order=order,
            new_status=new_status,
            actor_id=actor_id,
        )

        out_serializer = AdminKitchenOrderSerializer(updated_order)
        res = Response(out_serializer.data, status=status.HTTP_200_OK)
        res["ETag"] = updated_order.get_etag()
        return res
