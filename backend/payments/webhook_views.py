"""Inbound payment gateway webhooks (WH-PAY-001, WH-PAY-002)."""

from typing import Any, cast

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from payments.services import process_mpesa_callback, process_stripe_webhook


class MpesaWebhookView(APIView):
    """WH-PAY-001: Safaricom Daraja STK push asynchronous callback handler."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="M-Pesa STK Callback",
        request=dict,
        responses={200: dict},
    )
    def post(self, request: Request) -> Response:
        payload = cast(dict[str, Any], request.data)
        process_mpesa_callback(payload)
        # Safaricom expects a response envelope acknowledging receipt
        return Response(
            {"ResultCode": 0, "ResultDesc": "Accepted"},
            status=status.HTTP_200_OK,
        )


class StripeWebhookView(APIView):
    """WH-PAY-002: Stripe webhook event handler."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Stripe Event Webhook",
        request=dict,
        responses={200: dict},
    )
    def post(self, request: Request) -> Response:
        payload = cast(dict[str, Any], request.data)
        process_stripe_webhook(payload)
        return Response({"received": True}, status=status.HTTP_200_OK)
