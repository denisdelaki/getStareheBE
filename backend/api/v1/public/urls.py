"""URL routing for public tenant endpoints."""

from django.urls import path

from api.v1.public.views import (
    PublicDiningMenuView,
    PublicDiningOrderPlacementView,
    PublicDiningOrderTrackingView,
    PublicRoomDetailView,
    PublicRoomsListView,
    PublicTableQrResolveView,
    PublicTenantConfigView,
    PublicTenantThemeView,
)

urlpatterns = [
    path("tenant/config", PublicTenantConfigView.as_view(), name="public-tenant-config"),
    path("tenant/theme", PublicTenantThemeView.as_view(), name="public-tenant-theme"),
    path("rooms", PublicRoomsListView.as_view(), name="public-rooms-list"),
    path("rooms/<slug:slug>", PublicRoomDetailView.as_view(), name="public-room-detail"),
    path("dining/menu", PublicDiningMenuView.as_view(), name="public-dining-menu"),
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
