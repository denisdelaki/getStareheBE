"""URL routing for public tenant endpoints."""

from django.urls import path

from api.v1.experience_bookings import PublicExperienceReviewsView
from api.v1.public.views import (
    PublicBookingCreateView,
    PublicBookingDetailView,
    PublicBookingQuoteView,
    PublicDiningMenuView,
    PublicDiningOrderPlacementView,
    PublicDiningOrderTrackingView,
    PublicExperienceDetailView,
    PublicExperiencePhotoView,
    PublicExperiencesListView,
    PublicPaymentInitiateView,
    PublicPaymentStatusView,
    PublicRoomDetailView,
    PublicRoomsListView,
    PublicRoomTypePhotoView,
    PublicRoomUnitPhotoView,
    PublicSignedUploadView,
    PublicTableQrResolveView,
    PublicTableReservationCreateView,
    PublicTenantConfigView,
    PublicTenantThemeView,
)

urlpatterns = [
    path("tenant/config", PublicTenantConfigView.as_view(), name="public-tenant-config"),
    path("tenant/theme", PublicTenantThemeView.as_view(), name="public-tenant-theme"),
    path("rooms", PublicRoomsListView.as_view(), name="public-rooms-list"),
    path(
        "rooms/types/<uuid:room_type_id>/images/<int:index>",
        PublicRoomTypePhotoView.as_view(),
        name="public-room-type-photo",
    ),
    path(
        "rooms/units/<uuid:room_id>/images/<int:index>",
        PublicRoomUnitPhotoView.as_view(),
        name="public-room-unit-photo",
    ),
    path("rooms/<slug:slug>", PublicRoomDetailView.as_view(), name="public-room-detail"),
    path("experiences", PublicExperiencesListView.as_view(), name="public-experiences-list"),
    path(
        "experiences/<uuid:experience_id>/images/<int:index>", PublicExperiencePhotoView.as_view()
    ),
    path("experiences/<uuid:experience_id>/reviews", PublicExperienceReviewsView.as_view()),
    path(
        "experiences/<str:slug>",
        PublicExperienceDetailView.as_view(),
        name="public-experience-detail",
    ),
    path(
        "files/signed-upload",
        PublicSignedUploadView.as_view(),
        name="public-files-signed-upload",
    ),
    path("bookings/quote", PublicBookingQuoteView.as_view(), name="public-bookings-quote"),
    path("bookings", PublicBookingCreateView.as_view(), name="public-bookings-create"),
    path(
        "bookings/<str:reference>",
        PublicBookingDetailView.as_view(),
        name="public-bookings-detail",
    ),
    path(
        "payments/initiate",
        PublicPaymentInitiateView.as_view(),
        name="public-payments-initiate",
    ),
    path(
        "payments/<uuid:paymentId>/status",
        PublicPaymentStatusView.as_view(),
        name="public-payments-status",
    ),
    path("dining/menu", PublicDiningMenuView.as_view(), name="public-dining-menu"),
    path(
        "dining/reservations",
        PublicTableReservationCreateView.as_view(),
        name="public-dining-reservations-create",
    ),
    path(
        "dining/tables/<str:qrToken>",
        PublicTableQrResolveView.as_view(),
        name="public-dining-table-resolve",
    ),
    path(
        "dining/orders",
        PublicDiningOrderPlacementView.as_view(),
        name="public-dining-order-create",
    ),
    path(
        "dining/orders/<str:trackingToken>",
        PublicDiningOrderTrackingView.as_view(),
        name="public-dining-order-track",
    ),
]
