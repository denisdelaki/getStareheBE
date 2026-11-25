"""URL routing for member portal endpoints."""

from django.urls import path

from api.v1.member.views import MemberProfileView

urlpatterns = [
    path("profile", MemberProfileView.as_view(), name="member-profile"),
]
