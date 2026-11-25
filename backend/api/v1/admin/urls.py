"""URL routing for tenant staff admin endpoints."""

from django.urls import path

from api.v1.admin.views import (
    AdminRoomsInventoryView,
    AdminRoomStatusUpdateView,
    AdminRoomTypesListView,
)

urlpatterns = [
    # Room units physical inventory (ADM-ROM-001, ADM-ROM-002)
    path("rooms", AdminRoomsInventoryView.as_view(), name="admin-rooms-inventory"),
    # Room status patch (ADM-ROM-003)
    path(
        "rooms/<str:roomNumber>/status",
        AdminRoomStatusUpdateView.as_view(),
        name="admin-room-status-update",
    ),
    # Room types catalog (ADM-CAT-001)
    path("rooms/types", AdminRoomTypesListView.as_view(), name="admin-room-types-list"),
]
