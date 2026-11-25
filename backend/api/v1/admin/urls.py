"""URL routing for tenant staff admin endpoints."""

from django.urls import path

from api.v1.admin.views import (
    AdminKitchenOrderStatusUpdateView,
    AdminKitchenOrdersView,
    AdminMenuItemDetailView,
    AdminMenuItemsView,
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
    # Menu Items catalog (ADM-MNU-001, ADM-MNU-002)
    path("menu/items", AdminMenuItemsView.as_view(), name="admin-menu-items"),
    # Menu Item update (ADM-MNU-003)
    path("menu/items/<uuid:id>", AdminMenuItemDetailView.as_view(), name="admin-menu-item-detail"),
    # Kitchen Kanban active orders (ADM-KIT-001)
    path("kitchen/orders", AdminKitchenOrdersView.as_view(), name="admin-kitchen-orders"),
    # Kitchen order status transition (ADM-KIT-002)
    path(
        "kitchen/orders/<uuid:id>/status",
        AdminKitchenOrderStatusUpdateView.as_view(),
        name="admin-kitchen-order-status-update",
    ),
]
