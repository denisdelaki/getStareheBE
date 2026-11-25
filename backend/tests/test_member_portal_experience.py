"""Integration tests for Member Portal Experience.

MEM-FAV-001..003, MBR-NTF-001..002, MBR-REF-001, MBR-CNS-001.
"""

import pytest
from django.test import RequestFactory
from rest_framework import status

from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from members.models import MemberFavorite, MemberNotification
from tenants.models import Tenant


@pytest.fixture
def member_client(hotel_tenant: Tenant, member_user: User, rf: RequestFactory) -> TenantClient:
    cfg = hotel_tenant.config
    cfg.config["capabilities"] = ["lodging", "dining", "loyalty", "favorites"]
    cfg.save(update_fields=["config"])
    req = rf.get("/")
    _, raw_token, csrf_token = create_session(member_user, audience="member", request=req)
    return TenantClient(
        host="hotela.getstarehe.com",
        session_token=raw_token,
        audience="member",
        csrf_token=csrf_token,
    )


@pytest.fixture
def staff_client(hotel_tenant: Tenant, admin_user: User, rf: RequestFactory) -> TenantClient:
    req = rf.get("/")
    _, raw_token, csrf_token = create_session(admin_user, audience="admin", request=req)
    return TenantClient(
        host="hotela.getstarehe.com",
        session_token=raw_token,
        audience="admin",
        csrf_token=csrf_token,
    )


@pytest.mark.django_db
class TestMemberFavorites:
    """MEM-FAV-001, MEM-FAV-002, MEM-FAV-003: Member saved favorites."""

    def test_member_favorites_lifecycle(
        self,
        hotel_tenant: Tenant,
        member_user: User,
        member_client: TenantClient,
    ) -> None:
        """Member can add, list with category filter, and delete favorites."""
        # 1. Empty initially
        list_res = member_client.get("/api/v1/member/favorites")
        assert list_res.status_code == status.HTTP_200_OK
        assert list_res.data == []

        # 2. Add stays favorite (MEM-FAV-002)
        create_res = member_client.post(
            "/api/v1/member/favorites",
            data={
                "category": "stays",
                "itemId": "deluxe-suite",
                "title": "Deluxe Ocean Suite",
                "subtitle": "King Bed • Ocean View",
                "imageUrl": "https://images.example.com/deluxe.jpg",
                "rate": "From KES 25,000 / night",
                "link": "/rooms/deluxe-ocean-suite",
            },
        )
        assert create_res.status_code == status.HTTP_201_CREATED
        fav_id = create_res.data["id"]
        assert create_res.data["title"] == "Deluxe Ocean Suite"

        # 3. Add experiences favorite
        exp_res = member_client.post(
            "/api/v1/member/favorites",
            data={
                "category": "experiences",
                "itemId": "sunset-dhow",
                "title": "Sunset Dhow Cruise",
                "link": "/experiences/sunset-dhow",
            },
        )
        assert exp_res.status_code == status.HTTP_201_CREATED
        exp_id = exp_res.data["id"]

        # 4. List all favorites (MEM-FAV-001)
        all_res = member_client.get("/api/v1/member/favorites")
        assert all_res.status_code == status.HTTP_200_OK
        assert len(all_res.data) == 2

        # 5. List with category filter
        stays_res = member_client.get("/api/v1/member/favorites?category=stays")
        assert stays_res.status_code == status.HTTP_200_OK
        assert len(stays_res.data) == 1
        assert stays_res.data[0]["id"] == fav_id

        # 6. Delete favorite (MEM-FAV-003)
        del_res = member_client.delete(f"/api/v1/member/favorites/{fav_id}")
        assert del_res.status_code == status.HTTP_204_NO_CONTENT

        # 7. Verify deletion
        after_del = member_client.get("/api/v1/member/favorites")
        assert len(after_del.data) == 1
        assert after_del.data[0]["id"] == exp_id

    def test_favorites_disabled_capability_returns_403(
        self,
        hotel_tenant: Tenant,
        member_client: TenantClient,
    ) -> None:
        """When favorites capability is disabled for tenant, endpoint returns 403."""
        cfg = hotel_tenant.config
        cfg.config["capabilities"] = ["lodging", "dining"]
        cfg.save(update_fields=["config"])

        res = member_client.get("/api/v1/member/favorites")
        assert res.status_code == status.HTTP_403_FORBIDDEN
        assert "CAPABILITY_DISABLED" in res.data["error"]["code"]


@pytest.mark.django_db
class TestMemberNotifications:
    """MBR-NTF-001, MBR-NTF-002: Member in-app notifications."""

    def test_notifications_listing_and_read_mark(
        self,
        hotel_tenant: Tenant,
        member_user: User,
        member_client: TenantClient,
    ) -> None:
        """Member can list unread/all notifications and mark individual as read."""
        # Seed two notifications
        n1 = MemberNotification.objects.create(
            tenant_id=hotel_tenant.id,
            user_id=member_user.id,
            title="Booking Confirmed",
            message="Your reservation SH-2026-0482 is confirmed.",
            notification_type="booking",
            is_read=False,
        )
        MemberNotification.objects.create(
            tenant_id=hotel_tenant.id,
            user_id=member_user.id,
            title="Special Offer",
            message="Enjoy 20% off at the Dhow Grill tonight.",
            notification_type="promotion",
            is_read=True,
        )

        # List all
        list_res = member_client.get("/api/v1/member/notifications")
        assert list_res.status_code == status.HTTP_200_OK
        assert len(list_res.data) == 2

        # Filter unread only
        unread_res = member_client.get("/api/v1/member/notifications?unread_only=true")
        assert unread_res.status_code == status.HTTP_200_OK
        assert len(unread_res.data) == 1
        assert unread_res.data[0]["id"] == str(n1.id)

        # Mark n1 as read (MBR-NTF-002)
        read_res = member_client.patch(f"/api/v1/member/notifications/{n1.id}/read")
        assert read_res.status_code == status.HTTP_200_OK
        assert read_res.data["isRead"] is True
        assert read_res.data["readAt"] is not None

        # Verify no unread remaining
        unread_after = member_client.get("/api/v1/member/notifications?unread_only=true")
        assert len(unread_after.data) == 0


@pytest.mark.django_db
class TestMemberReferralAndConsent:
    """MBR-REF-001, MBR-CNS-001: Member referral and consent management."""

    def test_member_referral_info(
        self,
        hotel_tenant: Tenant,
        member_client: TenantClient,
    ) -> None:
        """MBR-REF-001: Member can retrieve unique referral link, code, and balance."""
        res = member_client.get("/api/v1/member/referral")
        assert res.status_code == status.HTTP_200_OK
        assert "referralCode" in res.data
        assert "referralUrl" in res.data
        assert "hotela.getstarehe.com" in res.data["referralUrl"]
        assert res.data["totalReferred"] == 0
        assert res.data["currency"] == "KES"

    def test_member_consent_lifecycle(
        self,
        hotel_tenant: Tenant,
        member_client: TenantClient,
    ) -> None:
        """MBR-CNS-001: Member can view and update privacy consent flags with audit."""
        # 1. Fetch initial consent
        get_res = member_client.get("/api/v1/member/consent")
        assert get_res.status_code == status.HTTP_200_OK
        assert get_res.data["essentialCookies"] is True
        assert get_res.data["marketingEmail"] is False
        assert "ETag" in get_res.headers

        # 2. Update consent
        patch_res = member_client.patch(
            "/api/v1/member/consent",
            data={
                "marketingEmail": True,
                "marketingSms": True,
                "thirdPartyAnalytics": False,
            },
        )
        assert patch_res.status_code == status.HTTP_200_OK
        assert patch_res.data["marketingEmail"] is True
        assert patch_res.data["marketingSms"] is True
        assert len(patch_res.data["consentHistory"]) == 1
        assert "marketing_email" in patch_res.data["consentHistory"][0]["changes"]

    def test_staff_cannot_access_member_endpoints(
        self,
        staff_client: TenantClient,
    ) -> None:
        """Audience isolation: staff user receives 401 when trying to access member portal."""
        fav_res = staff_client.get("/api/v1/member/favorites")
        assert fav_res.status_code == status.HTTP_401_UNAUTHORIZED

        cns_res = staff_client.get("/api/v1/member/consent")
        assert cns_res.status_code == status.HTTP_401_UNAUTHORIZED

    def test_member_tenant_isolation(
        self,
        hotel_tenant: Tenant,
        other_tenant: Tenant,
        member_user: User,
        rf: RequestFactory,
    ) -> None:
        """Tenant isolation: Member favorite in Tenant A cannot be deleted by user in Tenant B."""
        cfg_b = other_tenant.config
        cfg_b.config["capabilities"] = ["lodging", "dining", "favorites"]
        cfg_b.save(update_fields=["config"])

        # Create other tenant user and client
        user_b = User.objects.create_user(
            email="guest_b@hotelb.com",
            password="ValidPassword123!",
            tenant=other_tenant,
            audience="member",
        )
        fav_a = MemberFavorite.objects.create(
            tenant_id=hotel_tenant.id,
            user_id=member_user.id,
            category="stays",
            title="Ocean Villa",
            link="/rooms/ocean-villa",
        )

        req = rf.get("/")
        _, raw_token, csrf_token = create_session(user_b, audience="member", request=req)
        client_b = TenantClient(
            host="hotelb.getstarehe.com",
            session_token=raw_token,
            audience="member",
            csrf_token=csrf_token,
        )

        # Deleting Tenant A's favorite from Tenant B returns 404
        del_res = client_b.delete(f"/api/v1/member/favorites/{fav_a.id}")
        assert del_res.status_code == status.HTTP_404_NOT_FOUND
