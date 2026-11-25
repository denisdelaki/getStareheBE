"""URL routing for tenant staff admin endpoints."""

from django.urls import path

from api.v1.admin.views import AdminRoomTypesListView

urlpatterns = [
    # Primary catalog rooms route (aligned with inventory)
    path("rooms", AdminRoomTypesListView.as_view(), name="admin-rooms-list"),
    # Compatibility route for room types
    path("rooms/types", AdminRoomTypesListView.as_view(), name="admin-room-types-list"),
]
