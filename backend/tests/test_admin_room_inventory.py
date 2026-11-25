"""Tests for Admin Room Unit inventory & status updates (ADM-ROM-001..003)."""

from typing import cast

import pytest
from rest_framework import status

from catalog.models import Room, RoomType
from core.testing.client import TenantClient
from tenants.models import Tenant


@pytest.fixture
def hotel_room_type(hotel_tenant: Tenant) -> RoomType:
    return cast(
        RoomType,
        RoomType.unscoped.create(
            tenant_id=hotel_tenant.id,
            name="Deluxe Safari Suite",
            slug="deluxe-safari-suite",
            base_occupancy=2,
            max_occupancy=4,
            base_price_minor=3500000,
            currency="KES",
        ),
    )


@pytest.fixture
def hotel_room_unit(hotel_tenant: Tenant, hotel_room_type: RoomType) -> Room:
    return cast(
        Room,
        Room.unscoped.create(
            tenant_id=hotel_tenant.id,
            room_type=hotel_room_type,
            room_number="101",
            floor="Ground Floor",
            status="available",
            notes="Garden facing unit",
        ),
    )


@pytest.mark.django_db
class TestAdminRoomInventory:
    """Tests ADM-ROM-001 (list), ADM-ROM-002 (create), and ADM-ROM-003 (status update)."""

    def test_list_admin_rooms_success(
        self,
        authenticated_admin_client: TenantClient,
        hotel_room_unit: Room,
    ) -> None:
        """ADM-ROM-001 lists room units with associated roomType and current status."""
        response = authenticated_admin_client.get("/api/v1/admin/rooms")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert "items" in data
        assert len(data["items"]) >= 1
        item = data["items"][0]
        assert item["roomNumber"] == "101"
        assert item["status"] == "available"
        assert item["roomType"]["slug"] == "deluxe-safari-suite"

    def test_create_admin_room_unit_success(
        self,
        authenticated_admin_client: TenantClient,
        hotel_room_type: RoomType,
        hotel_tenant: Tenant,
    ) -> None:
        """ADM-ROM-002 adds new physical room to inventory."""
        payload = {
            "roomTypeId": str(hotel_room_type.id),
            "roomNumber": "102",
            "floor": "First Floor",
            "status": "available",
            "notes": "Pool view balcony",
        }
        response = authenticated_admin_client.post(
            "/api/v1/admin/rooms",
            data=payload,
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.data
        assert data["roomNumber"] == "102"
        assert data["floor"] == "First Floor"
        assert "ETag" in response.headers

        # Verify DB
        room = Room.unscoped.get(tenant_id=hotel_tenant.id, room_number="102")
        assert room.status == "available"

    def test_update_room_status_requires_if_match_precondition(
        self,
        authenticated_admin_client: TenantClient,
        hotel_room_unit: Room,
    ) -> None:
        """ADM-ROM-003 returns 428 PRECONDITION_REQUIRED when If-Match is missing."""
        response = authenticated_admin_client.patch(
            f"/api/v1/admin/rooms/{hotel_room_unit.room_number}/status",
            data={"status": "cleaning"},
        )
        assert response.status_code == status.HTTP_428_PRECONDITION_REQUIRED
        assert response.json()["error"]["code"] == "PRECONDITION_REQUIRED"

    def test_update_room_status_precondition_failed_on_stale_etag(
        self,
        authenticated_admin_client: TenantClient,
        hotel_room_unit: Room,
    ) -> None:
        """ADM-ROM-003 returns 412 PRECONDITION_FAILED on mismatched ETag."""
        response = authenticated_admin_client.patch(
            f"/api/v1/admin/rooms/{hotel_room_unit.room_number}/status",
            data={"status": "cleaning"},
            HTTP_IF_MATCH='"999"',
        )
        assert response.status_code == status.HTTP_412_PRECONDITION_FAILED
        assert response.json()["error"]["code"] == "PRECONDITION_FAILED"

    def test_update_room_status_success(
        self,
        authenticated_admin_client: TenantClient,
        hotel_room_unit: Room,
    ) -> None:
        """ADM-ROM-003 transitions room status and increments version ETag."""
        response = authenticated_admin_client.patch(
            f"/api/v1/admin/rooms/{hotel_room_unit.room_number}/status",
            data={"status": "cleaning", "notes": "Guest checked out; deep cleaning in progress."},
            HTTP_IF_MATCH=f'"{hotel_room_unit.version}"',
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert data["status"] == "cleaning"
        assert data["notes"] == "Guest checked out; deep cleaning in progress."
        assert response.headers["ETag"] == f'"{hotel_room_unit.version + 1}"'

        hotel_room_unit.refresh_from_db()
        assert hotel_room_unit.status == "cleaning"

    def test_dining_tenant_cannot_access_lodging_rooms(
        self,
        dining_tenant: Tenant,
        rf: object,
    ) -> None:
        """Tenants without 'lodging' capability receive 403 CAPABILITY_DISABLED."""
        from django.test import RequestFactory

        from identity.models import User
        from identity.services import create_session

        staff = User.objects.create_user(
            email="bistro.manager@talisman.com",
            password="BistroPassword123!",
            first_name="Chef",
            last_name="Staff",
            audience="admin",
            tenant=dining_tenant,
            is_staff=True,
        )
        req = RequestFactory().get("/")
        _, raw_token, csrf_token = create_session(staff, audience="admin", request=req)
        client = TenantClient(
            host="dining.getstarehe.com",
            session_token=raw_token,
            audience="admin",
            csrf_token=csrf_token,
        )

        response = client.get("/api/v1/admin/rooms")
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert response.json()["error"]["code"] == "CAPABILITY_DISABLED"
