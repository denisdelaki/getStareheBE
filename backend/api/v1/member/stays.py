"""Member access to stays linked at the front desk."""

from typing import Any, cast
from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from booking.models import Booking
from booking.services import check_out_booking, link_member_stay
from core.errors.catalog import NotFoundError
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability, IsAudience
from core.throttling.rates import SensitiveActionThrottle
from identity.authentication import MemberSessionAuthentication
from identity.models import User


def _require_member_tenant(request: Request) -> tuple[User, UUID]:
    user = cast(User, request.user)
    if user.tenant_id is None:
        raise NotFoundError("Member user has no associated tenant.")
    return user, user.tenant_id


class MemberStaySerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    reference = serializers.CharField()
    roomNumber = serializers.SerializerMethodField()
    roomTitle = serializers.CharField(source="room_title")
    roomSlug = serializers.CharField(source="room_slug")
    checkIn = serializers.DateField(source="check_in")
    checkOut = serializers.DateField(source="check_out")
    nights = serializers.IntegerField()
    adults = serializers.IntegerField()
    children = serializers.IntegerField()
    totalMinor = serializers.IntegerField(source="total_minor")
    status = serializers.CharField()
    version = serializers.IntegerField()

    def get_roomNumber(self, obj: Booking) -> str:
        room = obj.assigned_room
        return room.room_number if room and room.tenant_id == obj.tenant_id else ""


class MemberStayPageSerializer(serializers.Serializer[Any]):
    items = MemberStaySerializer(many=True)
    nextCursor = serializers.CharField(allow_null=True)
    hasMore = serializers.BooleanField()


class LinkStaySerializer(serializers.Serializer[Any]):
    code = serializers.CharField(max_length=32)


class MemberStayView(APIView):
    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member"), HasCapability("lodging")]

    def result(self, booking: Booking) -> Response:
        response = Response(MemberStaySerializer(booking).data)
        response["ETag"] = booking.get_etag()
        response["Cache-Control"] = "private, no-store"
        return response


class MemberStaysView(MemberStayView):
    @extend_schema(responses=MemberStayPageSerializer)
    def get(self, request: Request) -> Response:
        user, tenant_id = _require_member_tenant(request)
        rows = Booking.objects.select_related("assigned_room").filter(
            tenant_id=tenant_id, member_id=user.id
        )
        paginator = Base64CursorPagination()
        page = paginator.paginate_queryset(rows, request)
        response = paginator.get_paginated_response(MemberStaySerializer(page, many=True).data)
        response["Cache-Control"] = "private, no-store"
        return response


class MemberLinkStayView(MemberStayView):
    throttle_classes = [SensitiveActionThrottle]

    @extend_schema(request=LinkStaySerializer, responses=MemberStaySerializer)
    def post(self, request: Request) -> Response:
        user, tenant_id = _require_member_tenant(request)
        serializer = LinkStaySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = link_member_stay(tenant_id, user.id, serializer.validated_data["code"])
        return self.result(booking)


class MemberCheckOutView(MemberStayView):
    throttle_classes = [SensitiveActionThrottle]

    @extend_schema(request=None, responses=MemberStaySerializer)
    def post(self, request: Request, id: UUID) -> Response:
        user, tenant_id = _require_member_tenant(request)
        booking = check_out_booking(
            tenant_id,
            id,
            user.id,
            request.headers.get("If-Match"),
            self_checkout=True,
        )
        return self.result(booking)
