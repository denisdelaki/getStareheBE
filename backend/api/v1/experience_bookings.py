"""Service visits: member requests, staff fulfillment and verified public reviews."""

from typing import Any, cast
from uuid import UUID

from django.db.models import Avg, Count, QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import ExperienceBooking
from catalog.selectors import experience_bookings, list_published_experiences
from catalog.services import change_experience_booking, request_experience, review_experience
from core.errors.catalog import NotFoundError
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability, HasPermission, IsAudience
from core.tenancy.context import get_active_tenant_id
from identity.authentication import AdminSessionAuthentication, MemberSessionAuthentication
from identity.models import User


def _require_tenant_user(request: Request) -> tuple[User, UUID]:
    user = cast(User, request.user)
    if user.tenant_id is None:
        raise NotFoundError("User has no associated tenant.")
    return user, user.tenant_id


class RequestVisitSerializer(serializers.Serializer[Any]):
    experienceId = serializers.UUIDField()
    startsAt = serializers.DateTimeField()


class VisitStatusSerializer(serializers.Serializer[Any]):
    status = serializers.ChoiceField(choices=["confirmed", "completed", "cancelled"])


class ReviewSerializer(serializers.Serializer[Any]):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1500, trim_whitespace=True)
    reviewedAt = serializers.DateTimeField(source="reviewed_at", read_only=True)


class BookingSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    experienceId = serializers.UUIDField(source="experience_id")
    title = serializers.CharField(source="experience.name")
    startsAt = serializers.DateTimeField(source="starts_at")
    status = serializers.CharField()


class MemberBookingSerializer(BookingSerializer):
    rating = serializers.IntegerField(allow_null=True)
    comment = serializers.CharField()
    canReview = serializers.SerializerMethodField()

    def get_canReview(self, obj: ExperienceBooking) -> bool:
        return bool(
            obj.status == "completed"
            and obj.completed_at
            and obj.experience.is_published
            and obj.experience.status == "published"
        )


class StaffBookingSerializer(BookingSerializer):
    memberName = serializers.SerializerMethodField()

    def get_memberName(self, obj: ExperienceBooking) -> str:
        return f"{obj.member.first_name} {obj.member.last_name}".strip() or "Member"


class CursorPageSerializer(serializers.Serializer[Any]):
    nextCursor = serializers.CharField(allow_null=True)
    hasMore = serializers.BooleanField()


class MemberVisitPageSerializer(CursorPageSerializer):
    items = MemberBookingSerializer(many=True)


class StaffVisitPageSerializer(CursorPageSerializer):
    items = StaffBookingSerializer(many=True)


class ExperienceReviewPageSerializer(CursorPageSerializer):
    items = ReviewSerializer(many=True)
    count = serializers.IntegerField()
    average = serializers.FloatField(allow_null=True)


def booking_page(
    request: Request, rows: QuerySet[ExperienceBooking], serializer: type[BookingSerializer]
) -> Response:
    paginator = Base64CursorPagination()
    page = paginator.paginate_queryset(rows, request)
    response = paginator.get_paginated_response(serializer(page, many=True).data)
    response["Cache-Control"] = "private, no-store"
    return response


class MemberExperienceBookingsView(APIView):
    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member"), HasCapability("experiences")]

    @extend_schema(responses=MemberVisitPageSerializer)
    def get(self, request: Request) -> Response:
        user, tenant_id = _require_tenant_user(request)
        rows = experience_bookings(tenant_id).filter(member_id=user.id)
        return booking_page(request, rows, MemberBookingSerializer)

    @extend_schema(request=RequestVisitSerializer, responses={201: MemberBookingSerializer})
    def post(self, request: Request) -> Response:
        user, tenant_id = _require_tenant_user(request)
        payload = RequestVisitSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        data = payload.validated_data
        booking = request_experience(tenant_id, user.id, data["experienceId"], data["startsAt"])
        return Response(MemberBookingSerializer(booking).data, status=201)


class MemberExperienceReviewView(APIView):
    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member"), HasCapability("experiences")]

    @extend_schema(request=ReviewSerializer, responses=MemberBookingSerializer)
    def put(self, request: Request, booking_id: UUID) -> Response:
        user, tenant_id = _require_tenant_user(request)
        payload = ReviewSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        booking = review_experience(tenant_id, user.id, booking_id, **payload.validated_data)
        return Response(MemberBookingSerializer(booking).data)


class StaffExperienceBookingsView(APIView):
    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("experiences"),
        HasPermission("bookings:read"),
    ]

    @extend_schema(responses=StaffVisitPageSerializer)
    def get(self, request: Request) -> Response:
        _, tenant_id = _require_tenant_user(request)
        rows = experience_bookings(tenant_id).filter(status__in=["requested", "confirmed"])
        return booking_page(request, rows, StaffBookingSerializer)


class StaffExperienceBookingStatusView(APIView):
    authentication_classes = [AdminSessionAuthentication]
    permission_classes = [
        IsAuthenticated,
        IsAudience("admin"),
        HasCapability("experiences"),
        HasPermission("bookings:write"),
    ]

    @extend_schema(request=VisitStatusSerializer, responses=StaffBookingSerializer)
    def patch(self, request: Request, booking_id: UUID) -> Response:
        user, tenant_id = _require_tenant_user(request)
        payload = VisitStatusSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        booking = change_experience_booking(
            tenant_id, user.id, booking_id, payload.validated_data["status"]
        )
        return Response(StaffBookingSerializer(booking).data)


class PublicExperienceReviewsView(APIView):
    authentication_classes = []
    permission_classes = [HasCapability("experiences")]

    @extend_schema(responses=ExperienceReviewPageSerializer)
    def get(self, request: Request, experience_id: UUID) -> Response:
        tenant_id = get_active_tenant_id()
        if (
            not tenant_id
            or not list_published_experiences(tenant_id).filter(id=experience_id).exists()
        ):
            raise NotFoundError("Experience not found.")
        reviews = ExperienceBooking.objects.filter(
            tenant_id=tenant_id,
            member__tenant_id=tenant_id,
            experience_id=experience_id,
            status="completed",
            completed_at__isnull=False,
            reviewed_at__isnull=False,
            rating__isnull=False,
            experience__tenant_id=tenant_id,
            experience__is_published=True,
            experience__status="published",
        ).only("rating", "comment", "reviewed_at")
        paginator = Base64CursorPagination()
        paginator.ordering = "-reviewed_at"
        paginator.page_size = 5
        page = paginator.paginate_queryset(reviews, request)
        response = paginator.get_paginated_response(ReviewSerializer(page, many=True).data)
        response.data.update(reviews.aggregate(count=Count("id"), average=Avg("rating")))
        response["Cache-Control"] = "no-store"
        return response
