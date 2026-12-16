"""URL routing for tenant staff admin endpoints."""

from django.urls import path

from api.v1.admin.views import (
    AdminBookingCheckInView,
    AdminBookingCheckOutView,
    AdminBookingLinkCodeView,
    AdminBookingsView,
    AdminBookingTimelineView,
    AdminGuestsListView,
    AdminKitchenOrderStatusUpdateView,
    AdminKitchenOrdersView,
    AdminMenuItemDetailView,
    AdminMenuItemsView,
    AdminPaymentRefundView,
    AdminPaymentsListView,
    AdminRoomDetailView,
    AdminRoomsInventoryView,
    AdminRoomStatusUpdateView,
    AdminRoomTypeDetailView,
    AdminRoomTypesListView,
    AdminServiceImagesView,
    AdminServicePublishView,
    AdminServicesListView,
    AdminSignedUploadView,
    AdminStaffListCreateView,
    AdminStaffResetPasswordView,
    AdminTableReservationsView,
    AdminTableStatusUpdateView,
    AdminTablesView,
)
from api.v1.experience_bookings import (
    StaffExperienceBookingStatusView,
    StaffExperienceBookingsView,
)

urlpatterns = [
    path("experience-bookings", StaffExperienceBookingsView.as_view()),
    path(
        "experience-bookings/<uuid:booking_id>/status", StaffExperienceBookingStatusView.as_view()
    ),
    # Room units physical inventory (ADM-ROM-001, ADM-ROM-002)
    path("rooms", AdminRoomsInventoryView.as_view(), name="admin-rooms-inventory"),
    # Room types catalog (ADM-CAT-001)
    path("rooms/types", AdminRoomTypesListView.as_view(), name="admin-room-types-list"),
    path(
        "rooms/types/<uuid:id>",
        AdminRoomTypeDetailView.as_view(),
        name="admin-room-type-detail",
    ),
    path(
        "rooms/<uuid:id>",
        AdminRoomDetailView.as_view(),
        name="admin-room-detail",
    ),
    # Room status patch (ADM-ROM-003)
    path(
        "rooms/<str:roomNumber>/status",
        AdminRoomStatusUpdateView.as_view(),
        name="admin-room-status-update",
    ),
    # Bookings listing (ADM-BKG-001)
    path("bookings", AdminBookingsView.as_view(), name="admin-bookings-list"),
    # Bookings timeline matrix (ADM-BKG-002)
    path("bookings/timeline", AdminBookingTimelineView.as_view(), name="admin-bookings-timeline"),
    # Booking check-in ceremony (ADM-BKG-004)
    path(
        "bookings/<uuid:id>/check-in",
        AdminBookingCheckInView.as_view(),
        name="admin-booking-check-in",
    ),
    path("bookings/<uuid:id>/link-code", AdminBookingLinkCodeView.as_view()),
    path("bookings/<uuid:id>/check-out", AdminBookingCheckOutView.as_view()),
    # File presigned upload (ADM-UPL-001)
    path("files/signed-upload", AdminSignedUploadView.as_view(), name="admin-files-signed-upload"),
    # Restaurant tables (ADM-TAB-001)
    path("tables", AdminTablesView.as_view(), name="admin-tables-list"),
    # Table status update (ADM-TAB-002)
    path(
        "tables/<uuid:id>/status",
        AdminTableStatusUpdateView.as_view(),
        name="admin-table-status-update",
    ),
    # Scheduled table reservations (ADM-TAB-003, ADM-TAB-004)
    path("reservations", AdminTableReservationsView.as_view(), name="admin-reservations"),
    # Services & Experiences catalog (ADM-SRV-001, ADM-SRV-002)
    path("services", AdminServicesListView.as_view(), name="admin-services-list"),
    path(
        "services/<uuid:id>/images",
        AdminServiceImagesView.as_view(),
        name="admin-service-images",
    ),
    # Service publish toggle (ADM-SRV-003)
    path(
        "services/<uuid:id>/publish",
        AdminServicePublishView.as_view(),
        name="admin-service-publish",
    ),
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
    # Tenant staff directory, creation, and password reset (ADM-STF-001..003)
    path("staff", AdminStaffListCreateView.as_view(), name="admin-staff-list-create"),
    path(
        "staff/<uuid:employee_id>/reset-password",
        AdminStaffResetPasswordView.as_view(),
        name="admin-staff-reset-password",
    ),
    # Tenant payment transactions & refunds (ADM-PAY-001, ADM-PAY-002)
    path("payments", AdminPaymentsListView.as_view(), name="admin-payments-list"),
    path(
        "payments/<uuid:payment_id>/refund",
        AdminPaymentRefundView.as_view(),
        name="admin-payment-refund",
    ),
    # Tenant guests / CRM directory (ADM-GST-001)
    path("guests", AdminGuestsListView.as_view(), name="admin-guests-list"),
]
