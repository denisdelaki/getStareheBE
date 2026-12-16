"""Tests for Admin Room Unit inventory & status updates (ADM-ROM-001..003)."""

from typing import cast

import pytest
from django.test import RequestFactory
from rest_framework import status

from catalog.models import Room, RoomType
from core.audit.models import AuditEvent
from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from tenants.models import Tenant

ROOM_TYPES = "/api/v1/admin/rooms/types"
ROOM_TYPE = {
    "name": "Garden Suite",
    "description": "Ground floor with a private terrace.",
    "basePriceMinor": 875000,
}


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
class TestAdminRoomTypes:
    def test_create_unpublished_type_and_assign_it(
        self, authenticated_admin_client: TenantClient, admin_user: User, hotel_tenant: Tenant
    ) -> None:
        client = authenticated_admin_client
        response = client.post(ROOM_TYPES, {**ROOM_TYPE, "name": "  Garden Suite  "})
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Garden Suite"
        assert data["description"] == ROOM_TYPE["description"]
        assert data["slug"] == "garden-suite"
        assert data["basePriceMinor"] == 875000 and data["priceDisplay"] == "KES 8,750/night"
        assert data["isPublished"] is False
        assert data["baseOccupancy"] == data["maxOccupancy"] == 2
        assert response["ETag"] == '"1"'
        page = client.get(ROOM_TYPES).json()
        assert page["canCreate"] and page["items"] == [data]
        assert client.get("/api/v1/public/rooms/garden-suite").status_code == 404
        assert (
            AuditEvent.objects.filter(
                action="catalog.room_type.created",
                tenant_id=hotel_tenant.id,
                user_id=admin_user.id,
                resource_id=data["id"],
            ).count()
            == 1
        )
        unit = client.post("/api/v1/admin/rooms", {"roomNumber": "202", "roomTypeId": data["id"]})
        assert unit.status_code == 201
        assert unit.json()["roomType"]["id"] == data["id"]
        assert unit.json()["roomType"]["basePriceMinor"] == 875000

    def test_tenant_scoped_creation_publication_and_assignment(
        self, authenticated_admin_client: TenantClient, hotel_tenant: Tenant, other_tenant: Tenant
    ) -> None:
        client = authenticated_admin_client
        other = RoomType.unscoped.create(
            tenant_id=other_tenant.id,
            name="Garden Suite",
            slug="garden-suite",
            base_price_minor=350000,
        )
        payload = {**ROOM_TYPE, "tenantId": str(other_tenant.id), "isPublished": True}
        result = client.post(ROOM_TYPES, payload)
        assert result.status_code == 201
        created = result.json()
        assert RoomType.unscoped.get(pk=created["id"]).tenant_id == hotel_tenant.id
        assert client.get(ROOM_TYPES).json()["items"] == [created]
        public = client.get("/api/v1/public/rooms/garden-suite").json()
        assert public["id"] == created["id"] and public["description"] == ROOM_TYPE["description"]
        duplicate = client.post(ROOM_TYPES, {**ROOM_TYPE, "name": "garden SUITE"})
        assert duplicate.status_code == 409
        assert client.post(ROOM_TYPES, {**ROOM_TYPE, "name": "Garden-Suite"}).status_code == 409
        unit = client.post(
            "/api/v1/admin/rooms", {"roomNumber": "203", "roomTypeId": str(other.id)}
        )
        assert unit.status_code == 404
        assert not Room.unscoped.filter(tenant_id=hotel_tenant.id).exists()

    def test_reject_invalid_type(self, authenticated_admin_client: TenantClient) -> None:
        for change in (
            {"name": "   "},
            {"name": "A" * 256},
            {"description": "   "},
            {"basePriceMinor": 0},
            {"basePriceMinor": -100},
            {"basePriceMinor": 101},
            {"basePriceMinor": 2**63},
        ):
            assert (
                authenticated_admin_client.post(ROOM_TYPES, {**ROOM_TYPE, **change}).status_code
                == 400
            )
        assert authenticated_admin_client.post(ROOM_TYPES, {"name": "Suite"}).status_code == 400
        assert not RoomType.unscoped.exists()

    def test_view_only_staff_cannot_create(
        self, authenticated_admin_client: TenantClient, admin_user: User
    ) -> None:
        admin_user.role = "staff"
        admin_user.save()
        assert authenticated_admin_client.get(ROOM_TYPES).json()["canCreate"] is False
        denied = authenticated_admin_client.post(ROOM_TYPES, ROOM_TYPE)
        assert denied.status_code == 403
        assert denied.json()["error"]["code"] == "PERMISSION_DENIED"
        assert not RoomType.unscoped.exists()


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
        denied = client.post(ROOM_TYPES, ROOM_TYPE)
        assert denied.status_code == 403
        assert denied.json()["error"]["code"] == "CAPABILITY_DISABLED"
