"""Views for tenant admin operations (ADM-CAT-001)."""

import re
from datetime import date, timedelta
from io import BytesIO
from typing import Any, cast
from uuid import UUID, uuid4

from django.conf import settings
from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ParseError
from rest_framework.parsers import JSONParser
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.admin.serializers import (
    AdminBookingCheckInSerializer,
    AdminBookingListItemSerializer,
    AdminGuestListItemSerializer,
    AdminKitchenOrderSerializer,
    AdminKitchenOrderStatusUpdateSerializer,
    AdminMenuItemCreateUpdateSerializer,
    AdminMenuItemSerializer,
    AdminPaymentRefundRequestSerializer,
    AdminPaymentRefundResponseSerializer,
    AdminPaymentsListResponseSerializer,
    AdminRoomCreateSerializer,
    AdminRoomListItemSerializer,
    AdminRoomStatusUpdateSerializer,
    AdminRoomTypeCreateSerializer,
    AdminRoomTypePageSerializer,
    AdminRoomTypeSerializer,
    AdminRoomTypeUpdateSerializer,
    AdminRoomUpdateSerializer,
    AdminServiceCreateSerializer,
    AdminServiceListItemSerializer,
    AdminServicePublishSerializer,
    AdminStaffCreateRequestSerializer,
    AdminStaffListItemSerializer,
    AdminStaffResetPasswordRequestSerializer,
    AdminStayChangeSerializer,
    AdminStayCodeSerializer,
    AdminTableListItemSerializer,
    AdminTableReservationCreateSerializer,
    AdminTableReservationListItemSerializer,
    AdminTableStatusUpdateSerializer,
    AdminTimelineRowSerializer,
    SignedUploadRequestSerializer,
    SignedUploadResponseSerializer,
    resolve_saved_catalog_images,
)
from booking.models import Booking
from booking.selectors import get_booking_timeline, list_admin_bookings
from booking.services import check_in_booking, check_out_booking, replace_link_code
from catalog.selectors import (
    get_room_by_id,
    get_room_by_number,
    get_room_type_by_id,
    get_service_by_id,
    list_admin_room_types,
    list_admin_rooms,
    list_admin_services,
)
from catalog.services import (
    create_room,
    create_room_type,
    create_service,
    publish_service,
    update_room,
    update_room_status,
    update_room_type,
)
from core.concurrency.optimistic import check_optimistic_concurrency
from core.errors.catalog import NotFoundError
from core.files.storage import generate_presigned_upload_url
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability, HasPermission, IsAudience
from dining.selectors import (
    get_kitchen_order_by_id,
    get_menu_item_by_id,
    get_table_by_id,
    list_admin_menu_items,
    list_admin_reservations,
    list_admin_tables,
    list_kitchen_orders,
)
from dining.services import (
    create_menu_item,
    create_table_reservation,
    update_kitchen_order_status,
    update_menu_item,
    update_table_status,
)
from identity.authentication import AdminSessionAuthentication
from identity.models import User
from identity.services import create_tenant_employee, reset_tenant_employee_password
from payments.selectors import (
    enrich_payments_for_admin,
    get_admin_payments_summary,
    list_admin_payments,
)
from payments.services import refund_payment
from tenants.models import Tenant


class AdminRoomTypesListView(APIView):
    """Tenant room type catalog, including unpublished types for inventory assignment."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
    ]

    def get_permissions(self) -> list[BasePermission]:
        permission = "catalog.write" if self.request.method == "POST" else "catalog.view"
        return cast(list[BasePermission], [*super().get_permissions(), HasPermission(permission)()])

    @extend_schema(
        summary="List Admin Room Types",
        responses={200: AdminRoomTypePageSerializer},
    )
    def get(self, request: Request) -> Response:
        user = cast(User, request.user)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        qs = list_admin_room_types(tenant_id)
        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        serializer = AdminRoomTypeSerializer(page, many=True)
        response = paginator.get_paginated_response(serializer.data)
        response.data["canCreate"] = "catalog.write" in user.permissions
        response["Cache-Control"] = "private, no-store"
        return response

    @extend_schema(
        summary="Create Admin Room Type",
        request=AdminRoomTypeCreateSerializer,
        responses={201: AdminRoomTypeSerializer},
    )
    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        serializer = AdminRoomTypeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        room_type = create_room_type(tenant_id, serializer.validated_data, str(user.id))
        response = Response(AdminRoomTypeSerializer(room_type).data, status=status.HTTP_201_CREATED)
        response["ETag"] = room_type.get_etag()
        return response


class AdminRoomTypeDetailView(APIView):
    """Retrieve or update an existing tenant RoomType (including adding/removing images)."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
    ]

    def get_permissions(self) -> list[BasePermission]:
        permission = "catalog.view" if self.request.method == "GET" else "catalog.write"
        return cast(list[BasePermission], [*super().get_permissions(), HasPermission(permission)()])

    @extend_schema(
        summary="Get Admin Room Type",
        responses={200: AdminRoomTypeSerializer},
    )
    def get(self, request: Request, id: UUID) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")
        room_type = get_room_type_by_id(tenant_id, id)
        if not room_type:
            raise NotFoundError("Room type not found for this property.")
        res = Response(AdminRoomTypeSerializer(room_type).data, status=status.HTTP_200_OK)
        res["ETag"] = room_type.get_etag()
        res["Cache-Control"] = "private, no-store"
        return res

    def _update(self, request: Request, id: UUID) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        with transaction.atomic():
            room_type = get_room_type_by_id(tenant_id, id, for_update=True)
            if not room_type:
                raise NotFoundError("Room type not found for this property.")

            if request.headers.get("If-Match"):
                check_optimistic_concurrency(room_type, request)

            serializer = AdminRoomTypeUpdateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            validated = dict(serializer.validated_data)

            if "images" in validated:
                validated["images"] = resolve_saved_catalog_images(
                    incoming_images=validated["images"],
                    existing_raw_images=room_type.images,
                    photo_prefix=f"/api/v1/public/rooms/types/{room_type.id}/images/",
                )

            updated = update_room_type(room_type, validated, str(request.user.id))

        refreshed = get_room_type_by_id(tenant_id, updated.id) or updated
        res = Response(AdminRoomTypeSerializer(refreshed).data, status=status.HTTP_200_OK)
        res["ETag"] = refreshed.get_etag()
        return res

    @extend_schema(
        summary="Update Admin Room Type",
        request=AdminRoomTypeUpdateSerializer,
        responses={200: AdminRoomTypeSerializer},
    )
    def patch(self, request: Request, id: UUID) -> Response:
        return self._update(request, id)

    @extend_schema(
        summary="Replace Admin Room Type",
        request=AdminRoomTypeUpdateSerializer,
        responses={200: AdminRoomTypeSerializer},
    )
    def put(self, request: Request, id: UUID) -> Response:
        return self._update(request, id)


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
        if not get_room_type_by_id(tenant_id, serializer.validated_data["room_type_id"]):
            raise NotFoundError("Room type not found for this property.")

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


class AdminRoomDetailView(APIView):
    """Retrieve or update a physical room unit (number, type, floor, status, notes, images)."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
    ]

    @extend_schema(
        summary="Get Admin Room Unit",
        responses={200: AdminRoomListItemSerializer},
    )
    def get(self, request: Request, id: UUID) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")
        room = get_room_by_id(tenant_id, id)
        if not room:
            raise NotFoundError("Room not found in property inventory.")
        res = Response(AdminRoomListItemSerializer(room).data, status=status.HTTP_200_OK)
        res["ETag"] = room.get_etag()
        res["Cache-Control"] = "private, no-store"
        return res

    def _update(self, request: Request, id: UUID) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        with transaction.atomic():
            room = get_room_by_id(tenant_id, id, for_update=True)
            if not room:
                raise NotFoundError("Room not found in property inventory.")

            if request.headers.get("If-Match"):
                check_optimistic_concurrency(room, request)

            serializer = AdminRoomUpdateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            validated = dict(serializer.validated_data)

            if "room_type_id" in validated and not get_room_type_by_id(
                tenant_id, validated["room_type_id"]
            ):
                raise NotFoundError("Room type not found for this property.")

            if "images" in validated:
                validated["images"] = resolve_saved_catalog_images(
                    incoming_images=validated["images"],
                    existing_raw_images=room.images,
                    photo_prefix=f"/api/v1/public/rooms/units/{room.id}/images/",
                )

            updated = update_room(room, validated, str(request.user.id))

        refreshed = get_room_by_id(tenant_id, updated.id) or updated
        res = Response(AdminRoomListItemSerializer(refreshed).data, status=status.HTTP_200_OK)
        res["ETag"] = refreshed.get_etag()
        return res

    @extend_schema(
        summary="Update Admin Room Unit",
        request=AdminRoomUpdateSerializer,
        responses={200: AdminRoomListItemSerializer},
    )
    def patch(self, request: Request, id: UUID) -> Response:
        return self._update(request, id)

    @extend_schema(
        summary="Replace Admin Room Unit",
        request=AdminRoomUpdateSerializer,
        responses={200: AdminRoomListItemSerializer},
    )
    def put(self, request: Request, id: UUID) -> Response:
        return self._update(request, id)


class AdminRoomStatusUpdateView(APIView):
    """ADM-ROM-003: Update room housekeeping status with optimistic concurrency (If-Match)."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
        HasPermission("rooms:write"),
    ]

    @extend_schema(
        summary="Update Room Housekeeping Status",
        request=AdminRoomStatusUpdateSerializer,
        responses={200: AdminRoomListItemSerializer},
    )
    @transaction.atomic
    def patch(self, request: Request, roomNumber: str) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        room = get_room_by_number(tenant_id, roomNumber, for_update=True)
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


class AdminBookingsView(APIView):
    """ADM-BKG-001: Staff view listing hotel bookings with status and date filters."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
        HasPermission("bookings:read"),
    ]

    @extend_schema(
        summary="List Hotel Bookings",
        responses={200: AdminBookingListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        status_filter = request.query_params.get("status")
        room_type_id = request.query_params.get("roomTypeId")
        start_date = request.query_params.get("startDate")
        end_date = request.query_params.get("endDate")

        qs = list_admin_bookings(
            tenant_id=tenant_id,
            status_filter=status_filter,
            room_type_id=room_type_id,
            start_date=start_date,  # type: ignore[arg-type]
            end_date=end_date,  # type: ignore[arg-type]
        )

        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = AdminBookingListItemSerializer(qs, many=True)
            return Response({"items": serializer.data, "nextCursor": None, "hasMore": False})

        serializer = AdminBookingListItemSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminStayActionView(APIView):
    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
        HasPermission("bookings:write"),
    ]

    def result(self, booking: Booking, code: str | None = None) -> Response:
        data = (
            AdminStayCodeSerializer(booking, context={"link_code": code}).data
            if code
            else AdminStayChangeSerializer(booking).data
        )
        response = Response(data)
        response["ETag"] = booking.get_etag()
        response["Cache-Control"] = "private, no-store"
        return response


class AdminBookingCheckInView(AdminStayActionView):
    @extend_schema(request=AdminBookingCheckInSerializer, responses=AdminStayCodeSerializer)
    def post(self, request: Request, id: UUID) -> Response:
        user = cast(User, request.user)
        if user.tenant_id is None:
            raise NotFoundError("Staff user has no associated tenant.")
        serializer = AdminBookingCheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking, code = check_in_booking(
            user.tenant_id,
            id,
            serializer.validated_data["room_id"],
            user.id,
            request.headers.get("If-Match"),
        )
        return self.result(booking, code)


class AdminBookingLinkCodeView(AdminStayActionView):
    @extend_schema(request=None, responses=AdminStayCodeSerializer)
    def post(self, request: Request, id: UUID) -> Response:
        user = cast(User, request.user)
        if user.tenant_id is None:
            raise NotFoundError("Staff user has no associated tenant.")
        booking, code = replace_link_code(
            user.tenant_id, id, user.id, request.headers.get("If-Match")
        )
        return self.result(booking, code)


class AdminBookingCheckOutView(AdminStayActionView):
    @extend_schema(request=None, responses=AdminStayChangeSerializer)
    def post(self, request: Request, id: UUID) -> Response:
        user = cast(User, request.user)
        if user.tenant_id is None:
            raise NotFoundError("Staff user has no associated tenant.")
        booking = check_out_booking(
            user.tenant_id,
            id,
            user.id,
            request.headers.get("If-Match"),
            self_checkout=False,
        )
        return self.result(booking)


class AdminTablesView(APIView):
    """ADM-TAB-001: Staff view listing physical restaurant tables, capacity and statuses."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("tableReservations"),
        HasPermission("tables:read"),
    ]

    @extend_schema(
        summary="List Restaurant Tables",
        responses={200: AdminTableListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        station = request.query_params.get("station")
        status_filter = request.query_params.get("status")
        tables = list_admin_tables(
            tenant_id=tenant_id,
            station=station,
            status_filter=status_filter,
        )

        serializer = AdminTableListItemSerializer(tables, many=True)
        return Response({"items": serializer.data, "count": len(tables)}, status=status.HTTP_200_OK)


class AdminTableStatusUpdateView(APIView):
    """ADM-TAB-002: Update table occupancy state (Available, Occupied, Reserved)."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("tableReservations"),
        HasPermission("tables:write"),
    ]

    @extend_schema(
        summary="Update Table Status",
        request=AdminTableStatusUpdateSerializer,
        responses={200: AdminTableListItemSerializer},
    )
    def patch(self, request: Request, id: str) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        table = get_table_by_id(tenant_id, id)
        if not table:
            raise NotFoundError(f"Dining table '{id}' not found.")

        # Optimistic concurrency check (If-Match)
        check_optimistic_concurrency(table, request)

        serializer = AdminTableStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor_id = str(request.user.id)
        new_status = serializer.validated_data["status"]
        updated_table = update_table_status(
            table=table,
            new_status=new_status,
            actor_id=actor_id,
        )

        out_serializer = AdminTableListItemSerializer(updated_table)
        res = Response(out_serializer.data, status=status.HTTP_200_OK)
        res["ETag"] = updated_table.get_etag()
        return res


class AdminTableReservationsView(APIView):
    """ADM-TAB-003 & ADM-TAB-004: Scheduled dining table reservations."""

    authentication_classes = [AdminSessionAuthentication]

    def get_permissions(self) -> list[Any]:
        perms: list[Any] = [
            IsAuthenticated(),
            IsAudience("admin")(),
            HasCapability("tableReservations")(),
        ]
        if self.request.method == "POST":
            perms.append(HasPermission("reservations:write")())
        else:
            perms.append(HasPermission("reservations:read")())
        return perms

    @extend_schema(
        summary="List Table Reservations",
        responses={200: AdminTableReservationListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        date_filter = request.query_params.get("date")
        status_filter = request.query_params.get("status")

        qs = list_admin_reservations(
            tenant_id=tenant_id,
            date_filter=date_filter,  # type: ignore[arg-type]
            status_filter=status_filter,
        )

        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(qs, request, view=self)

        if page is None:
            serializer = AdminTableReservationListItemSerializer(qs, many=True)
            return Response({"items": serializer.data, "nextCursor": None, "hasMore": False})

        serializer = AdminTableReservationListItemSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        summary="Create Table Reservation",
        request=AdminTableReservationCreateSerializer,
        responses={201: AdminTableReservationListItemSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        serializer = AdminTableReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        actor_id = str(request.user.id)
        reservation = create_table_reservation(
            tenant_id=tenant_id,
            data=serializer.validated_data,
            actor_id=actor_id,
        )

        out_serializer = AdminTableReservationListItemSerializer(reservation)
        res = Response(out_serializer.data, status=status.HTTP_201_CREATED)
        res["ETag"] = reservation.get_etag()
        return res


class ServiceCreateJSONParser(JSONParser):
    def parse(self, stream: Any, media_type: str | None = None, parser_context: Any = None) -> Any:
        body = stream.read(settings.DATA_UPLOAD_MAX_MEMORY_SIZE + 1)
        if len(body) > settings.DATA_UPLOAD_MAX_MEMORY_SIZE:
            raise ParseError("Service request is too large.")
        return super().parse(BytesIO(body), media_type, parser_context)


class AdminServicesListView(APIView):
    """ADM-SRV-001 & ADM-SRV-002: Service / experience offerings catalog for admin staff."""

    authentication_classes = [AdminSessionAuthentication]
    parser_classes = [ServiceCreateJSONParser]

    def get_permissions(self) -> list[Any]:
        perms: list[Any] = [
            IsAuthenticated(),
            IsAudience("admin")(),
            HasCapability("experiences")(),
        ]
        if self.request.method == "POST":
            perms.append(HasPermission("services:write")())
        else:
            perms.append(HasPermission("services:read")())
        return perms

    @extend_schema(
        summary="List Services Catalog",
        responses={200: AdminServiceListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")
        category = request.query_params.get("category")
        services = list_admin_services(tenant_id, category=category)
        serializer = AdminServiceListItemSerializer(services, many=True)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        etag_seed = "-".join(str(s.version) for s in services)
        import hashlib

        response["ETag"] = f'"{hashlib.sha256(etag_seed.encode()).hexdigest()[:16]}"'
        return response

    @extend_schema(
        summary="Create Service Offering",
        request=AdminServiceCreateSerializer,
        responses={201: AdminServiceListItemSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")
        serializer = AdminServiceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        price_kes = data.pop("priceKes", None)
        if price_kes is not None and not data.get("base_price_minor"):
            data["base_price_minor"] = price_kes * 100

        created = create_service(
            tenant_id=tenant_id,
            data=data,
            actor_id=str(request.user.id),
        )

        out_serializer = AdminServiceListItemSerializer(created)
        response = Response(out_serializer.data, status=status.HTTP_201_CREATED)
        response["ETag"] = created.get_etag()
        return response


class AdminServiceImagesView(APIView):
    """Retrieve images only for a service belonging to the authenticated tenant."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("experiences"),
        HasPermission("services:read"),
    ]

    @extend_schema(summary="Get service images", responses={200: dict})
    def get(self, request: Request, id: Any) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")
        service = get_service_by_id(tenant_id, id)
        if not service:
            raise NotFoundError(f"Service '{id}' not found.")
        response = Response({"images": service.images})
        response["Cache-Control"] = "private, no-store"
        return response


class AdminServicePublishView(APIView):
    """ADM-SRV-003: Toggle or update service published status."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("experiences"),
        HasPermission("services:write"),
    ]

    @extend_schema(
        summary="Publish or Unpublish Service",
        request=AdminServicePublishSerializer,
        responses={200: AdminServiceListItemSerializer},
    )
    def post(self, request: Request, id: Any) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")
        service = get_service_by_id(tenant_id, id)
        if not service:
            raise NotFoundError(f"Service '{id}' not found.")

        check_optimistic_concurrency(service, request)

        serializer = AdminServicePublishSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        publish_val = serializer.validated_data.get("publish", True)

        updated = publish_service(
            experience=service,
            publish=publish_val,
            actor_id=str(request.user.id),
        )

        out_serializer = AdminServiceListItemSerializer(updated)
        response = Response(out_serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = updated.get_etag()
        return response


class AdminBookingTimelineView(APIView):
    """ADM-BKG-002: Timeline matrix of rooms and bookings for date span."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("lodging"),
        HasPermission("bookings:read"),
    ]

    @extend_schema(
        summary="Get Room Bookings Timeline",
        responses={200: AdminTimelineRowSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        start_str = request.query_params.get("startDate") or request.query_params.get("start_date")
        end_str = request.query_params.get("endDate") or request.query_params.get("end_date")

        today = date.today()
        start = date.fromisoformat(start_str) if start_str else today
        end = date.fromisoformat(end_str) if end_str else today + timedelta(days=30)

        rows = get_booking_timeline(tenant_id, start, end)
        serializer = AdminTimelineRowSerializer(rows, many=True)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        # Compute ETag from bars
        etag_seed = str(len(rows)) + "-" + "-".join(str(len(r["bars"])) for r in rows)
        import hashlib

        response["ETag"] = f'"{hashlib.sha256(etag_seed.encode()).hexdigest()[:16]}"'
        return response


class AdminSignedUploadView(APIView):
    """ADM-UPL-001: Request pre-signed direct S3 upload URL for staff assets."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasPermission("files:upload"),
    ]

    @extend_schema(
        summary="Request Presigned Upload URL",
        request=SignedUploadRequestSerializer,
        responses={200: SignedUploadResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        serializer = SignedUploadRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        file_name = data["fileName"]
        content_type = data["contentType"]
        folder = data.get("folder", "uploads")

        clean_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", file_name)
        object_key = f"tenants/{tenant_id}/{folder}/{uuid4().hex[:12]}_{clean_name}"

        res = generate_presigned_upload_url(
            object_key=object_key,
            content_type=content_type,
        )
        return Response(res, status=status.HTTP_200_OK)


class AdminStaffListCreateView(APIView):
    """ADM-STF-001 / ADM-STF-002: List or create tenant employee accounts."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("admin"), HasPermission("staff:read")]

    def get_permissions(self) -> list[BasePermission]:
        if self.request.method == "POST":
            return [
                IsAuthenticated(),
                IsAudience("admin")(),
                HasPermission("staff:write")(),
            ]
        return [
            IsAuthenticated(),
            IsAudience("admin")(),
            HasPermission("staff:read")(),
        ]

    @extend_schema(
        summary="List Tenant Employees",
        responses={200: AdminStaffListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        employees = User.objects.filter(
            tenant_id=tenant_id,
            audience="admin",
        ).order_by("-created_at")
        serializer = AdminStaffListItemSerializer(employees, many=True)
        return Response({"items": serializer.data}, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Create Tenant Employee",
        request=AdminStaffCreateRequestSerializer,
        responses={201: dict, 400: dict, 409: dict},
    )
    def post(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        tenant = Tenant.objects.filter(id=tenant_id).first()
        if not tenant:
            raise NotFoundError("Associated tenant not found.")

        serializer = AdminStaffCreateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        employee, temp_password, expires_at = create_tenant_employee(
            tenant=tenant,
            email=data["email"],
            first_name=data["resolved_first_name"],
            last_name=data["resolved_last_name"],
            role=data.get("role", "staff"),
            phone=data.get("phone", ""),
            actor_user_id=str(request.user.id) if request.user else None,
        )

        emp_data = AdminStaffListItemSerializer(employee).data
        return Response(
            {
                "employee": emp_data,
                "credentials": {
                    "userId": str(employee.id),
                    "email": employee.email,
                    "temporaryPassword": temp_password,
                    "expiresAt": expires_at.isoformat(),
                    "mustChangePassword": True,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class AdminStaffResetPasswordView(APIView):
    """ADM-STF-003: Tenant admin resets an employee's password within their own tenant."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasPermission("staff:write"),
    ]

    @extend_schema(
        summary="Reset Tenant Employee Password",
        request=AdminStaffResetPasswordRequestSerializer,
        responses={200: dict, 404: dict},
    )
    def post(self, request: Request, employee_id: str) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        req_serializer = AdminStaffResetPasswordRequestSerializer(data=request.data or {})
        req_serializer.is_valid(raise_exception=True)
        reason = req_serializer.validated_data.get("reason", "")

        employee, temp_password, expires_at = reset_tenant_employee_password(
            tenant_id=tenant_id,
            employee_id=str(employee_id),
            actor_user_id=str(request.user.id) if request.user else None,
            reason=reason,
        )

        return Response(
            {
                "employee": AdminStaffListItemSerializer(employee).data,
                "credentials": {
                    "userId": str(employee.id),
                    "email": employee.email,
                    "temporaryPassword": temp_password,
                    "expiresAt": expires_at.isoformat(),
                    "mustChangePassword": True,
                },
            },
            status=status.HTTP_200_OK,
        )


class AdminPaymentsListView(APIView):
    """ADM-PAY-001: Lists tenant-scoped payment transactions and live KPI summary."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasPermission("payments:read"),
    ]

    @extend_schema(
        summary="List Tenant Payment Transactions",
        responses={200: AdminPaymentsListResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        status_filter = request.query_params.get("status")
        search_query = (request.query_params.get("search") or "").strip().lower()

        qs = list_admin_payments(tenant_id=tenant_id, status_filter=status_filter)
        enriched = enrich_payments_for_admin(tenant_id=tenant_id, transactions=list(qs))

        if search_query:
            enriched = [
                item
                for item in enriched
                if search_query in str(item.get("reference", "")).lower()
                or search_query in str(item.get("id", "")).lower()
                or search_query in str(item.get("guestName", "")).lower()
                or search_query in str(item.get("description", "")).lower()
                or search_query in str(item.get("method", "")).lower()
                or search_query in str(item.get("gatewayReference", "")).lower()
                or search_query in str(item.get("phoneNumber", "")).lower()
            ]

        summary = get_admin_payments_summary(tenant_id=tenant_id)
        return Response(
            {
                "items": enriched,
                "summary": summary,
            },
            status=status.HTTP_200_OK,
        )


class AdminPaymentRefundView(APIView):
    """ADM-PAY-002: Issues a refund on a tenant-scoped settled payment transaction."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasPermission("payments:write"),
    ]

    @extend_schema(
        summary="Refund Tenant Payment Transaction",
        request=AdminPaymentRefundRequestSerializer,
        responses={200: AdminPaymentRefundResponseSerializer, 400: dict, 404: dict},
    )
    def post(self, request: Request, payment_id: str) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        req_serializer = AdminPaymentRefundRequestSerializer(data=request.data or {})
        req_serializer.is_valid(raise_exception=True)
        reason = req_serializer.validated_data["reason"]

        updated_tx = refund_payment(
            tenant_id=tenant_id,
            payment_id=str(payment_id),
            reason=reason,
            actor_id=str(request.user.id) if request.user else None,
        )
        enriched_payment = enrich_payments_for_admin(
            tenant_id=tenant_id,
            transactions=[updated_tx],
        )[0]
        summary = get_admin_payments_summary(tenant_id=tenant_id)
        return Response(
            {
                "payment": enriched_payment,
                "summary": summary,
            },
            status=status.HTTP_200_OK,
        )


class AdminGuestsListView(APIView):
    """ADM-GST-001: Lists tenant-scoped guests aggregated from members and bookings."""

    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasPermission("guests:read"),
    ]

    @extend_schema(
        summary="List Tenant Guests",
        responses={200: AdminGuestListItemSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = getattr(request.user, "tenant_id", None)
        if not tenant_id:
            raise NotFoundError("Staff user has no associated tenant.")

        guests_by_email: dict[str, dict[str, Any]] = {}

        members = User.objects.filter(
            tenant_id=tenant_id,
            audience="member",
        ).order_by("-created_at")

        for member in members:
            email_key = member.email.lower()
            full_name = f"{member.first_name} {member.last_name}".strip() or member.email
            prefs_dict = member.preferences if isinstance(member.preferences, dict) else {}
            prefs_parts = [f"{k}: {v}" for k, v in prefs_dict.items() if v not in (None, "", False)]
            guests_by_email[email_key] = {
                "id": str(member.id),
                "name": full_name,
                "email": member.email,
                "phone": member.phone or "",
                "staysCount": 0,
                "lifetimeMinor": 0,
                "currency": "KES",
                "isMember": True,
                "nextVisit": "—",
                "nextVisitDetails": "",
                "preferences": " · ".join(prefs_parts),
                "notes": "",
                "createdAt": member.created_at,
            }

        today = date.today()
        bookings = list_admin_bookings(tenant_id)
        for booking in bookings:
            email_key = (booking.guest_email or "").strip().lower()
            if not email_key:
                continue
            entry = guests_by_email.get(email_key)
            if entry is None:
                full_name = (
                    f"{booking.guest_first_name} {booking.guest_last_name}".strip()
                    or booking.guest_email
                )
                entry = {
                    "id": f"booking-{booking.id}",
                    "name": full_name,
                    "email": booking.guest_email,
                    "phone": booking.guest_phone or "",
                    "staysCount": 0,
                    "lifetimeMinor": 0,
                    "currency": booking.currency or "KES",
                    "isMember": False,
                    "nextVisit": "—",
                    "nextVisitDetails": "",
                    "preferences": "",
                    "notes": booking.special_requests or "",
                    "createdAt": booking.created_at,
                }
                guests_by_email[email_key] = entry

            entry["staysCount"] += 1
            entry["lifetimeMinor"] += int(booking.total_minor or 0)
            entry["currency"] = booking.currency or entry["currency"]
            if not entry["phone"] and booking.guest_phone:
                entry["phone"] = booking.guest_phone
            if not entry["notes"] and booking.special_requests:
                entry["notes"] = booking.special_requests
            if booking.check_in >= today and entry["nextVisit"] == "—":
                entry["nextVisit"] = booking.check_in.isoformat()
                entry["nextVisitDetails"] = (
                    f"{booking.room_title}, {booking.check_in.isoformat()} – "
                    f"{booking.check_out.isoformat()}"
                )

        items: list[dict[str, Any]] = []
        for entry in guests_by_email.values():
            stays_count = int(entry["staysCount"])
            if stays_count >= 3:
                segment = "Gold member"
            elif stays_count >= 2:
                segment = "Returning"
            else:
                segment = "Member" if entry["isMember"] else "Guest"

            items.append(
                {
                    "id": entry["id"],
                    "name": entry["name"],
                    "email": entry["email"],
                    "phone": entry["phone"],
                    "staysCount": stays_count,
                    "stays": f"{stays_count} {'stay' if stays_count == 1 else 'stays'}",
                    "lifetimeValue": round(int(entry["lifetimeMinor"]) / 100, 2),
                    "currency": entry["currency"],
                    "segment": segment,
                    "nextVisit": entry["nextVisit"],
                    "nextVisitDetails": entry["nextVisitDetails"],
                    "preferences": entry["preferences"],
                    "notes": entry["notes"],
                    "createdAt": entry["createdAt"],
                }
            )

        serializer = AdminGuestListItemSerializer(items, many=True)
        return Response({"items": serializer.data}, status=status.HTTP_200_OK)
