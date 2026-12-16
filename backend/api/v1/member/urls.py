"""URL routing for member portal endpoints."""

from django.urls import path

from api.v1.experience_bookings import MemberExperienceBookingsView, MemberExperienceReviewView
from api.v1.member.stays import MemberCheckOutView, MemberLinkStayView, MemberStaysView
from api.v1.member.views import (
    MemberConsentView,
    MemberFavoriteDetailView,
    MemberFavoritesView,
    MemberNotificationReadView,
    MemberNotificationsView,
    MemberProfileView,
    MemberReferralView,
)

urlpatterns = [
    path("bookings", MemberStaysView.as_view()),
    path("bookings/link", MemberLinkStayView.as_view()),
    path("bookings/<uuid:id>/check-out", MemberCheckOutView.as_view()),
    path("experience-bookings", MemberExperienceBookingsView.as_view()),
    path("experience-bookings/<uuid:booking_id>/review", MemberExperienceReviewView.as_view()),
    path("profile", MemberProfileView.as_view(), name="member-profile"),
    path("favorites", MemberFavoritesView.as_view(), name="member-favorites-list"),
    path(
        "favorites/<uuid:favorite_id>",
        MemberFavoriteDetailView.as_view(),
        name="member-favorite-detail",
    ),
    path(
        "notifications",
        MemberNotificationsView.as_view(),
        name="member-notifications-list",
    ),
    path(
        "notifications/<uuid:notification_id>/read",
        MemberNotificationReadView.as_view(),
        name="member-notification-read",
    ),
    path("referral", MemberReferralView.as_view(), name="member-referral"),
    path("consent", MemberConsentView.as_view(), name="member-consent"),
]
