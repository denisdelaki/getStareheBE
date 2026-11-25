"""API v1 master URL routing."""

from django.urls import include, path

urlpatterns = [
    path("public/", include("api.v1.public.urls")),
    path("platform/", include("api.v1.platform.urls")),
    path("admin/", include("api.v1.admin.urls")),
    path("member/", include("api.v1.member.urls")),
]
