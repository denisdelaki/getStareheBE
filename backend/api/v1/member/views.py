"""Views for member portal operations.

MBR-PRF-001, MBR-PRF-002, MEM-FAV-001..003, MBR-NTF-001..002, MBR-REF-001, MBR-CNS-001.
"""

from typing import Any
from uuid import UUID

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.member.serializers import (
    MemberConsentSerializer,
    MemberConsentUpdateSerializer,
    MemberFavoriteCreateSerializer,
    MemberFavoriteSerializer,
    MemberNotificationSerializer,
    MemberProfileSerializer,
    MemberProfileUpdateSerializer,
    MemberReferralSerializer,
)
from core.concurrency.optimistic import check_optimistic_concurrency
from core.errors.catalog import NotFoundError
from core.permissions.classes import HasCapability, IsAudience
from identity.authentication import MemberSessionAuthentication
from identity.models import User
from identity.services import update_member_profile
from members.selectors import (
    get_or_create_member_consent,
    get_or_create_member_referral,
    list_member_favorites,
    list_member_notifications,
)
from members.services import (
    add_member_favorite,
    mark_notification_as_read,
    remove_member_favorite,
    update_member_consent,
)


class MemberProfileView(APIView):
    """
    MBR-PRF-001 / MBR-PRF-002: Member personal profile and preferences.
    Supports optimistic concurrency via HTTP 'If-Match' header (412 on mismatch).
    """

    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member")]

    @extend_schema(
        summary="Get Member Profile",
        responses={200: MemberProfileSerializer},
    )
    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        serializer = MemberProfileSerializer(user)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = user.get_etag()
        return response

    @extend_schema(
        summary="Update Member Profile",
        request=MemberProfileUpdateSerializer,
        responses={200: MemberProfileSerializer},
    )
    def patch(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        serializer = MemberProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        check_optimistic_concurrency(user, request)

        updated_user = update_member_profile(user, serializer.validated_data)

        out_serializer = MemberProfileSerializer(updated_user)
        response = Response(out_serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = updated_user.get_etag()
        return response


class MemberFavoritesView(APIView):
    """
    MEM-FAV-001: List member saved favorites.
    MEM-FAV-002: Add item to member saved favorites.
    """

    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member"), HasCapability("favorites")]

    @extend_schema(
        summary="List Member Favorites",
        parameters=[
            OpenApiParameter(
                name="category",
                description="Filter by category (e.g. stays, experiences, comparisons)",
                required=False,
                type=str,
            ),
        ],
        responses={200: MemberFavoriteSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        category = request.query_params.get("category")
        favorites = list_member_favorites(
            tenant_id=tenant_id,
            user_id=user.id,
            category=category,
        )
        serializer = MemberFavoriteSerializer(favorites, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        summary="Add Member Favorite",
        request=MemberFavoriteCreateSerializer,
        responses={201: MemberFavoriteSerializer},
    )
    def post(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        serializer = MemberFavoriteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        favorite = add_member_favorite(
            tenant_id=tenant_id,
            user_id=user.id,
            category=data.get("category", "stays"),
            title=data.get("title", ""),
            subtitle=data.get("subtitle", ""),
            image_url=data.get("imageUrl", ""),
            rate=data.get("rate", ""),
            link=data.get("link", ""),
            item_id=data.get("itemId", ""),
            metadata=data.get("metadata", {}),
        )
        out_serializer = MemberFavoriteSerializer(favorite)
        return Response(out_serializer.data, status=status.HTTP_201_CREATED)


class MemberFavoriteDetailView(APIView):
    """
    MEM-FAV-003: Remove item from member saved favorites.
    """

    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member"), HasCapability("favorites")]

    @extend_schema(
        summary="Remove Member Favorite",
        responses={204: None},
    )
    def delete(self, request: Request, favorite_id: UUID) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        remove_member_favorite(
            tenant_id=tenant_id,
            user_id=user.id,
            favorite_id=favorite_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MemberNotificationsView(APIView):
    """
    MBR-NTF-001: List personal in-app and push notifications.
    """

    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member")]

    @extend_schema(
        summary="List Member Notifications",
        parameters=[
            OpenApiParameter(
                name="unread_only",
                description="Filter to unread notifications only",
                required=False,
                type=bool,
            ),
        ],
        responses={200: MemberNotificationSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        unread_raw = request.query_params.get("unread_only", "").lower()
        unread_only = unread_raw in ["true", "1", "yes"]

        notifications = list_member_notifications(
            tenant_id=tenant_id,
            user_id=user.id,
            unread_only=unread_only,
        )
        serializer = MemberNotificationSerializer(notifications, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class MemberNotificationReadView(APIView):
    """
    MBR-NTF-002: Mark specific notification as read.
    """

    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member")]

    @extend_schema(
        summary="Mark Notification as Read",
        request=None,
        responses={200: MemberNotificationSerializer},
    )
    def patch(self, request: Request, notification_id: UUID) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        notif = mark_notification_as_read(
            tenant_id=tenant_id,
            user_id=user.id,
            notification_id=notification_id,
        )
        serializer = MemberNotificationSerializer(notif)
        return Response(serializer.data, status=status.HTTP_200_OK)


class MemberReferralView(APIView):
    """
    MBR-REF-001: Retrieve member referral link, code, and reward tier balance.
    """

    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member")]

    @extend_schema(
        summary="Get Member Referral Info",
        responses={200: MemberReferralSerializer},
    )
    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        referral = get_or_create_member_referral(
            tenant_id=tenant_id,
            user_id=user.id,
            first_name=user.first_name,
        )

        host = request.get_host()
        referral_url = f"https://{host}/register?ref={referral.referral_code}"

        data: dict[str, Any] = {
            "referralCode": referral.referral_code,
            "referralUrl": referral_url,
            "totalReferred": referral.total_referred,
            "successfulBookings": referral.successful_bookings,
            "rewardBalanceMinor": referral.reward_balance_minor,
            "currency": referral.currency,
        }
        return Response(data, status=status.HTTP_200_OK)


class MemberConsentView(APIView):
    """
    MBR-CNS-001: Member privacy consent and GDPR/DPA flags.
    """

    authentication_classes = [MemberSessionAuthentication]
    permission_classes = [IsAuthenticated, IsAudience("member")]

    @extend_schema(
        summary="Get Member Consent Status",
        responses={200: MemberConsentSerializer},
    )
    def get(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        consent = get_or_create_member_consent(tenant_id=tenant_id, user_id=user.id)
        serializer = MemberConsentSerializer(consent)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = consent.get_etag()
        return response

    @extend_schema(
        summary="Update Member Consent Status",
        request=MemberConsentUpdateSerializer,
        responses={200: MemberConsentSerializer},
    )
    def patch(self, request: Request) -> Response:
        user = request.user
        if not isinstance(user, User):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        tenant_id = user.tenant_id
        if not tenant_id:
            raise NotFoundError("Tenant context missing for member.")

        serializer = MemberConsentUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        client_ip = request.META.get("REMOTE_ADDR", "")
        consent = update_member_consent(
            tenant_id=tenant_id,
            user_id=user.id,
            marketing_email=data.get("marketing_email"),
            marketing_sms=data.get("marketing_sms"),
            third_party_analytics=data.get("third_party_analytics"),
            actor_ip=client_ip,
        )
        out_serializer = MemberConsentSerializer(consent)
        response = Response(out_serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = consent.get_etag()
        return response
