"""URL routing for public tenant endpoints."""

from django.urls import path

from api.v1.public.views import (
    PublicBookingCreateView,
    PublicBookingDetailView,
    PublicBookingQuoteView,
    PublicDiningMenuView,
    PublicDiningOrderPlacementView,
    PublicDiningOrderTrackingView,
    PublicExperienceDetailView,
    PublicExperiencesListView,
    PublicRoomDetailView,
    PublicRoomsListView,
    PublicTableQrResolveView,
    PublicTableReservationCreateView,
    PublicTenantConfigView,
    PublicTenantThemeView,
)

urlpatterns = [
    path("tenant/config", PublicTenantConfigView.as_view(), name="public-tenant-config"),
    path("tenant/theme", PublicTenantThemeView.as_view(), name="public-tenant-theme"),
    path("rooms", PublicRoomsListView.as_view(), name="public-rooms-list"),
    path("rooms/<slug:slug>", PublicRoomDetailView.as_view(), name="public-room-detail"),
    path("experiences", PublicExperiencesListView.as_view(), name="public-experiences-list"),
    path(
        "experiences/<str:slug>",
        PublicExperienceDetailView.as_view(),
        name="public-experience-detail",
    ),
    path("bookings/quote", PublicBookingQuoteView.as_view(), name="public-bookings-quote"),
    path("bookings", PublicBookingCreateView.as_view(), name="public-bookings-create"),
    path(
        "bookings/<str:reference>",
        PublicBookingDetailView.as_view(),
        name="public-bookings-detail",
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
