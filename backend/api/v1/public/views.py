"""Public tenant configuration and theme token views (PUB-TEN-001, PUB-TEN-002)."""

import base64
import binascii
from typing import Any
from uuid import UUID

from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.admin.serializers import (
    SignedUploadRequestSerializer,
    SignedUploadResponseSerializer,
)
from api.v1.public.serializers import (
    PublicBookingCreateSerializer,
    PublicBookingDetailSerializer,
    PublicBookingQuoteInputSerializer,
    PublicBookingQuoteOutputSerializer,
    PublicExperienceSerializer,
    PublicMenuCategorySerializer,
    PublicOrderCreateSerializer,
    PublicOrderDetailSerializer,
    PublicPaymentInitiateRequestSerializer,
    PublicPaymentInitiateResponseSerializer,
    PublicPaymentStatusResponseSerializer,
    PublicRoomDetailSerializer,
    PublicRoomListItemSerializer,
    PublicTableReservationCreateSerializer,
    PublicTableReservationDetailSerializer,
    PublicTableResolveSerializer,
    PublicTenantConfigSerializer,
    PublicTenantThemeSerializer,
)
from booking.selectors import (
    calculate_stay_quote,
    get_booking_by_reference_and_token,
)
from booking.services import create_booking
from catalog.selectors import (
    get_published_experience_by_slug,
    get_published_room_by_slug,
    list_published_experiences,
    list_published_rooms,
    published_photo,
    room_type_photo,
    room_unit_photo,
)
from core.errors.catalog import NotFoundError
from core.files.storage import generate_presigned_upload_url
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability
from core.sessions.cookie_helpers import generate_csrf_token, set_csrf_cookie
from core.tenancy.context import get_active_tenant_id
from dining.selectors import (
    get_order_by_tracking_token,
    list_public_menu,
    resolve_table_by_qr_token,
)
from dining.services import create_dining_order, create_table_reservation
from payments.selectors import get_payment_by_id
from payments.services import initiate_payment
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
        response["Cache-Control"] = "no-cache"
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
        response["Cache-Control"] = "no-cache"
        response["Vary"] = "Host, Accept-Encoding"
        return response


def _decode_data_uri_image(photo: str | None) -> HttpResponse:
    header, _, payload = (photo or "").partition(",")
    formats: dict[str, tuple[str, bytes]] = {
        "data:image/jpeg;base64": ("image/jpeg", b"\xff\xd8\xff"),
        "data:image/png;base64": ("image/png", b"\x89PNG\r\n\x1a\n"),
        "data:image/webp;base64": ("image/webp", b"RIFF"),
    }
    if header not in formats:
        raise NotFoundError("Photo not found.")
    mime, signature = formats[header]
    try:
        raw = base64.b64decode(payload, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise NotFoundError("Photo not found.") from exc
    if not raw.startswith(signature):
        raise NotFoundError("Photo not found.")
    if mime == "image/webp" and raw[8:12] != b"WEBP":
        raise NotFoundError("Photo not found.")
    response = HttpResponse(raw, content_type=mime)
    response["Cache-Control"] = "private, max-age=60"
    response["X-Content-Type-Options"] = "nosniff"
    return response


class PublicRoomTypePhotoView(APIView):
    """Streams an uploaded room-type image stored as a validated data URI."""

    authentication_classes = []
    permission_classes = [HasCapability("lodging")]

    @extend_schema(
        responses={
            (200, "image/jpeg"): bytes,
            (200, "image/png"): bytes,
            (200, "image/webp"): bytes,
        }
    )
    def get(self, request: Request, room_type_id: UUID, index: int) -> HttpResponse:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id or index < 0 or index >= 8:
            raise NotFoundError("Photo not found.")
        photo = room_type_photo(str(tenant_id), room_type_id, index)
        return _decode_data_uri_image(photo)


class PublicRoomUnitPhotoView(APIView):
    """Streams an uploaded physical room image stored as a validated data URI."""

    authentication_classes = []
    permission_classes = [HasCapability("lodging")]

    @extend_schema(
        responses={
            (200, "image/jpeg"): bytes,
            (200, "image/png"): bytes,
            (200, "image/webp"): bytes,
        }
    )
    def get(self, request: Request, room_id: UUID, index: int) -> HttpResponse:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id or index < 0 or index >= 8:
            raise NotFoundError("Photo not found.")
        photo = room_unit_photo(str(tenant_id), room_id, index)
        return _decode_data_uri_image(photo)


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


class PublicTableQrResolveView(APIView):
    """PUB-DIN-005: Resolves table number and capacity from scanned QR code token."""

    permission_classes = [HasCapability("qrTableOrdering")]
    authentication_classes = []

    @extend_schema(
        summary="Resolve Table by QR Token",
        responses={200: PublicTableResolveSerializer, 404: dict},
    )
    def get(self, request: Request, qrToken: str) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        table = resolve_table_by_qr_token(tenant_id, qrToken)
        if not table:
            raise NotFoundError(f"Table with QR token '{qrToken}' not found or inactive.")

        serializer = PublicTableResolveSerializer(table)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        response["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response


class PublicDiningOrderPlacementView(APIView):
    """PUB-DIN-002: Places a guest dining order (table dine-in, takeaway, room service)."""

    permission_classes = [HasCapability("dining")]
    authentication_classes = []

    @extend_schema(
        summary="Place Dining Order",
        request=PublicOrderCreateSerializer,
        responses={201: PublicOrderDetailSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        serializer = PublicOrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = create_dining_order(
            tenant_id=tenant_id,
            data=serializer.validated_data,
        )

        out_serializer = PublicOrderDetailSerializer(order)
        response = Response(out_serializer.data, status=status.HTTP_201_CREATED)
        response["ETag"] = order.get_etag()
        return response


class PublicDiningOrderTrackingView(APIView):
    """PUB-DIN-003: Public order tracking by unguessable tracking token."""

    permission_classes = [HasCapability("dining")]
    authentication_classes = []

    @extend_schema(
        summary="Track Dining Order",
        responses={200: PublicOrderDetailSerializer, 404: dict},
    )
    def get(self, request: Request, trackingToken: str) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        order = get_order_by_tracking_token(tenant_id, trackingToken)
        if not order:
            raise NotFoundError(f"Order '{trackingToken}' not found.")

        serializer = PublicOrderDetailSerializer(order)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = order.get_etag()
        response["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response


class PublicBookingQuoteView(APIView):
    """PUB-BKG-001: Computes authoritative stay quotation with statutory 18% tax breakdown."""

    permission_classes = [HasCapability("lodging")]
    authentication_classes = []

    @extend_schema(
        summary="Calculate Stay Quotation",
        request=PublicBookingQuoteInputSerializer,
        responses={200: PublicBookingQuoteOutputSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        serializer = PublicBookingQuoteInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        val = serializer.validated_data

        guests_data = val.get("guests", {})
        adults = int(guests_data.get("adults", 1))
        children = int(guests_data.get("children", 0))

        quote_data = calculate_stay_quote(
            tenant_id=tenant_id,
            room_slug=val["room_slug"],
            check_in=val["check_in"],
            check_out=val["check_out"],
            adults=adults,
            children=children,
            add_ons=val.get("add_ons", []),
        )

        out_serializer = PublicBookingQuoteOutputSerializer(quote_data)
        return Response(out_serializer.data, status=status.HTTP_200_OK)


class PublicBookingCreateView(APIView):
    """PUB-BKG-002: Creates lodging stay reservation hold/booking."""

    permission_classes = [HasCapability("lodging")]
    authentication_classes = []

    @extend_schema(
        summary="Create Stay Reservation",
        request=PublicBookingCreateSerializer,
        responses={201: PublicBookingDetailSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        serializer = PublicBookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        booking = create_booking(
            tenant_id=tenant_id,
            data=serializer.validated_data,
        )

        out_serializer = PublicBookingDetailSerializer(booking)
        response = Response(out_serializer.data, status=status.HTTP_201_CREATED)
        response["Location"] = f"/api/v1/public/bookings/{booking.reference}"
        response["ETag"] = booking.get_etag()
        return response


class PublicBookingDetailView(APIView):
    """PUB-BKG-003: Retrieves confirmed booking summary by reference & access token."""

    permission_classes = [HasCapability("lodging")]
    authentication_classes = []

    @extend_schema(
        summary="Get Booking Details",
        responses={200: PublicBookingDetailSerializer, 404: dict},
    )
    def get(self, request: Request, reference: str) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        access_token = request.query_params.get("token") or request.META.get("HTTP_X_BOOKING_TOKEN")
        booking = get_booking_by_reference_and_token(
            tenant_id=tenant_id,
            reference=reference,
            access_token=access_token,
        )
        if not booking:
            raise NotFoundError(f"Booking with reference '{reference}' not found.")

        serializer = PublicBookingDetailSerializer(booking)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = booking.get_etag()
        response["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response


class PublicTableReservationCreateView(APIView):
    """PUB-DIN-004: Book dining table reservation for party size, date and slot."""

    permission_classes = [HasCapability("tableReservations")]
    authentication_classes = []

    @extend_schema(
        summary="Book Table Reservation",
        request=PublicTableReservationCreateSerializer,
        responses={201: PublicTableReservationDetailSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        serializer = PublicTableReservationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reservation = create_table_reservation(
            tenant_id=tenant_id,
            data=serializer.validated_data,
        )

        out_serializer = PublicTableReservationDetailSerializer(reservation)
        response = Response(out_serializer.data, status=status.HTTP_201_CREATED)
        response["Location"] = f"/api/v1/public/dining/reservations/{reservation.reference}"
        response["ETag"] = reservation.get_etag()
        return response


class PublicExperiencesListView(APIView):
    """PUB-EXP-001: List curated experiences and retreat activities by category."""

    permission_classes = [HasCapability("experiences")]
    authentication_classes = []

    @extend_schema(
        summary="List Curated Experiences",
        responses={200: PublicExperienceSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        category = request.query_params.get("category")
        experiences = list_published_experiences(tenant_id, category=category)
        serializer = PublicExperienceSerializer(experiences, many=True)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        # Compute collection ETag
        etag_seed = f"{tenant_id}:" + "-".join(f"{e.pk}:{e.version}" for e in experiences)
        import hashlib

        response["ETag"] = f'"{hashlib.sha256(etag_seed.encode()).hexdigest()[:16]}"'
        response["Cache-Control"] = "private, no-cache"
        return response


class PublicExperienceDetailView(APIView):
    """PUB-EXP-002: Fetch full experience itinerary, inclusions, and duration."""

    permission_classes = [HasCapability("experiences")]
    authentication_classes = []

    @extend_schema(
        summary="Get Experience Details",
        responses={200: PublicExperienceSerializer},
    )
    def get(self, request: Request, slug: str) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        experience = get_published_experience_by_slug(tenant_id, slug)
        if not experience:
            raise NotFoundError(f"Experience '{slug}' not found.")

        serializer = PublicExperienceSerializer(experience)
        response = Response(serializer.data, status=status.HTTP_200_OK)
        response["ETag"] = experience.get_etag()
        response["Cache-Control"] = "private, no-cache"
        return response


class PublicExperiencePhotoView(APIView):
    authentication_classes = []
    permission_classes = [HasCapability("experiences")]

    @extend_schema(responses={(200, "image/jpeg"): bytes, (200, "image/png"): bytes})
    def get(self, request: Request, experience_id: UUID, index: int) -> HttpResponse:
        tenant_id = get_active_tenant_id()
        if not tenant_id or index >= 5:
            raise NotFoundError("Photo not found.")
        photo = published_photo(str(tenant_id), experience_id, index)
        header, _, payload = (photo or "").partition(",")
        formats = {
            "data:image/jpeg;base64": ("image/jpeg", b"\xff\xd8\xff"),
            "data:image/png;base64": ("image/png", b"\x89PNG\r\n\x1a\n"),
        }
        if header not in formats:
            raise NotFoundError("Photo not found.")
        mime, signature = formats[header]
        try:
            raw = base64.b64decode(payload, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise NotFoundError("Photo not found.") from exc
        if not raw.startswith(signature):
            raise NotFoundError("Photo not found.")
        response = HttpResponse(raw, content_type=mime)
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class PublicSignedUploadView(APIView):
    """PUB-UPL-001: Request pre-signed direct S3 upload URL for guest attachments."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Request Presigned Upload URL",
        request=SignedUploadRequestSerializer,
        responses={200: SignedUploadResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        serializer = SignedUploadRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        file_name = data["fileName"]
        content_type = data["contentType"]
        folder = "guest_attachments"

        import re
        from uuid import uuid4

        clean_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", file_name)
        object_key = f"tenants/{tenant_id}/{folder}/{uuid4().hex[:12]}_{clean_name}"

        res = generate_presigned_upload_url(
            object_key=object_key,
            content_type=content_type,
        )
        return Response(res, status=status.HTTP_200_OK)


class PublicPaymentInitiateView(APIView):
    """PUB-PAY-001: Initiate M-Pesa STK push or Card PSP payment intent."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Initiate Payment Intent",
        request=PublicPaymentInitiateRequestSerializer,
        responses={201: PublicPaymentInitiateResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        serializer = PublicPaymentInitiateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        idempotency_key = request.headers.get("Idempotency-Key", "")

        tx = initiate_payment(
            tenant_id=tenant_id,
            booking_id=data.get("bookingId"),
            order_id=data.get("orderId"),
            method=data.get("method", "mpesa"),
            phone_number=data.get("phone_number", ""),
            return_url=data.get("return_url", ""),
            idempotency_key=idempotency_key,
        )

        out_serializer = PublicPaymentInitiateResponseSerializer(tx)
        return Response(out_serializer.data, status=status.HTTP_201_CREATED)


class PublicPaymentStatusView(APIView):
    """PUB-PAY-002: Poll asynchronous status of payment transaction."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Poll Payment Status",
        responses={200: PublicPaymentStatusResponseSerializer},
    )
    def get(self, request: Request, paymentId: Any) -> Response:
        tenant_id = (
            get_active_tenant_id()
            or getattr(request._request, "tenant_id", None)
            or getattr(request, "tenant_id", None)
        )
        if not tenant_id:
            raise NotFoundError("Tenant could not be resolved from Host header.")

        tx = get_payment_by_id(tenant_id, paymentId)
        if not tx:
            raise NotFoundError(f"Payment '{paymentId}' not found.")

        serializer = PublicPaymentStatusResponseSerializer(tx)
        return Response(serializer.data, status=status.HTTP_200_OK)
