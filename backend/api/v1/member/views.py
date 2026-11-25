"""Views for member profile operations (MBR-PRF-001, MBR-PRF-002)."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.member.serializers import (
    MemberProfileSerializer,
    MemberProfileUpdateSerializer,
)
from core.concurrency.optimistic import check_optimistic_concurrency
from core.permissions.classes import IsAudience
from identity.authentication import MemberSessionAuthentication
from identity.models import User
from identity.services import update_member_profile


class MemberProfileView(APIView):
    """
    MBR-PRF-001 / MBR-PRF-002: Member personal profile and preferences.
    Supports optimistic concurrency via HTTP 'If-Match' header (412 on mismatch)
    or body payload 'version' (409 on mismatch).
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

        # Standardized optimistic concurrency via mandatory HTTP If-Match header (428 / 412)
        check_optimistic_concurrency(user, request)

        # Update profile
        updated_user = update_member_profile(user, serializer.validated_data)

        out_serializer = MemberProfileSerializer(updated_user)
        response = Response(out_serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = updated_user.get_etag()
        return response
