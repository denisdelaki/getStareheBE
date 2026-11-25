"""URL routing for payment webhooks (WH-PAY-001, WH-PAY-002)."""

from django.urls import path

from payments.webhook_views import MpesaWebhookView, StripeWebhookView

urlpatterns = [
    path("mpesa", MpesaWebhookView.as_view(), name="webhook-payment-mpesa"),
    path("stripe", StripeWebhookView.as_view(), name="webhook-payment-stripe"),
]
