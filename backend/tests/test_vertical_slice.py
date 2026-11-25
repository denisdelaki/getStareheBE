"""End-to-end integration tests for Step 7: Thin Vertical Slice."""

from typing import Any, cast

import pytest
from rest_framework import status

from catalog.models import RoomType
from catalog.services import create_room_type
from core.testing.client import TenantClient
from identity.models import User
from tenants.models import Tenant


@pytest.fixture
def hotel_room(hotel_tenant: Tenant) -> RoomType:
    """Creates a sample published room type for the hotel tenant."""
    return create_room_type(
        tenant_id=hotel_tenant.id,
        data={
            "name": "Deluxe Forest View Room",
            "slug": "deluxe-forest-view",
            "description": "Panoramic balcony overlooking Mt. Kenya waterhole.",
            "base_occupancy": 2,
            "max_occupancy": 3,
            "base_price_minor": 1850000,
            "currency": "KES",
            "amenities": ["Balcony", "Fireplace", "Wi-Fi"],
            "images": ["https://images.unsplash.com/photo-1590490360182-c33d57733427"],
            "is_published": True,
        },
    )


@pytest.fixture
def draft_room(hotel_tenant: Tenant) -> RoomType:
    """Creates a draft (unpublished) room type for the hotel tenant."""
    return create_room_type(
        tenant_id=hotel_tenant.id,
        data={
            "name": "Under Renovation Suite",
            "slug": "under-renovation",
            "description": "Draft room not yet available.",
            "base_occupancy": 2,
            "max_occupancy": 2,
            "base_price_minor": 2500000,
            "currency": "KES",
            "amenities": ["Wi-Fi"],
            "images": [],
            "is_published": False,
        },
    )


@pytest.mark.django_db
class TestPublicCatalogVerticalSlice:
    """Tests for public catalog endpoints PUB-CAT-001 and PUB-CAT-003."""

    def test_hotel_public_rooms_directory(
        self,
        hotel_tenant: Tenant,
        hotel_room: RoomType,
        draft_room: RoomType,
    ) -> None:
        """PUB-CAT-001 lists only published rooms with currency/priceDisplay."""
        client = TenantClient(host="hotela.getstarehe.com")
        response = client.get("/api/v1/public/rooms")

        assert response.status_code == status.HTTP_200_OK
        data = cast(Any, response).json()
        assert "items" in data
        assert len(data["items"]) == 1
        item = data["items"][0]
        assert item["slug"] == "deluxe-forest-view"
        assert item["name"] == "Deluxe Forest View Room"
        assert item["basePriceMinor"] == 1850000
        assert item["currency"] == "KES"
        assert "18,500" in item["priceDisplay"]
        assert response.headers.get("Cache-Control") == "public, max-age=120"

    def test_dining_tenant_public_rooms_capability_disabled(
        self,
        dining_tenant: Tenant,
    ) -> None:
        """PUB-CAT-001 returns 403 CAPABILITY_DISABLED for dining-only property."""
        client = TenantClient(host="dining.getstarehe.com")
        response = client.get("/api/v1/public/rooms")

        assert response.status_code == status.HTTP_403_FORBIDDEN
        data = response.json()
        assert data["error"]["code"] == "CAPABILITY_DISABLED"
        assert "lodging" in data["error"]["message"].lower()

    def test_hotel_public_room_detail_success(
        self,
        hotel_tenant: Tenant,
        hotel_room: RoomType,
    ) -> None:
        """PUB-CAT-003 retrieves room detail with ETag header."""
        client = TenantClient(host="hotela.getstarehe.com")
        response = client.get(f"/api/v1/public/rooms/{hotel_room.slug}")

        assert response.status_code == status.HTTP_200_OK
        data = cast(Any, response).json()
        assert data["slug"] == hotel_room.slug
        assert data["name"] == hotel_room.name
        assert "ETag" in response.headers
        assert response.headers["ETag"] == hotel_room.get_etag()

    def test_hotel_public_room_detail_not_found(
        self,
        hotel_tenant: Tenant,
    ) -> None:
        """PUB-CAT-003 returns 404 for non-existent room slug."""
        client = TenantClient(host="hotela.getstarehe.com")
        response = client.get("/api/v1/public/rooms/non-existent-slug-404")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        assert data["error"]["code"] == "NOT_FOUND"


@pytest.mark.django_db
class TestAdminCatalogVerticalSlice:
    """Tests for staff admin catalog endpoint ADM-CAT-001."""

    def test_admin_room_types_list_includes_draft(
        self,
        hotel_tenant: Tenant,
        hotel_room: RoomType,
        draft_room: RoomType,
        admin_session: tuple[str, str],
    ) -> None:
        """ADM-CAT-001 lists both published and draft room types for property staff."""
        adm_token, csrf_token = admin_session
        client = TenantClient(
            host="hotela.getstarehe.com",
            session_token=adm_token,
            audience="admin",
            csrf_token=csrf_token,
        )

        response = client.get("/api/v1/admin/rooms/types")
        assert response.status_code == status.HTTP_200_OK
        data = cast(Any, response).json()
        assert len(data["items"]) == 2
        slugs = {item["slug"] for item in data["items"]}
        assert "deluxe-forest-view" in slugs
        assert "under-renovation" in slugs

    def test_admin_room_types_unauthorized_for_members(
        self,
        hotel_tenant: Tenant,
        member_session: tuple[str, str],
    ) -> None:
        """ADM-CAT-001 rejects member sessions with 403."""
        mbr_token, csrf_token = member_session
        client = TenantClient(
            host="hotela.getstarehe.com",
            session_token=mbr_token,
            audience="admin",  # Presentation as admin with member session
            csrf_token=csrf_token,
        )

        response = client.get("/api/v1/admin/rooms/types")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
class TestMemberProfileVerticalSlice:
    """Tests for member profile endpoints MBR-PRF-001 and MBR-PRF-002 with concurrency."""

    def test_get_member_profile_with_etag(
        self,
        hotel_tenant: Tenant,
        member_user: User,
        member_session: tuple[str, str],
    ) -> None:
        """MBR-PRF-001 retrieves profile with current version and ETag header."""
        mbr_token, csrf_token = member_session
        client = TenantClient(
            host="hotela.getstarehe.com",
            session_token=mbr_token,
            audience="member",
            csrf_token=csrf_token,
        )

        response = client.get("/api/v1/member/profile")
        assert response.status_code == status.HTTP_200_OK
        data = cast(Any, response).json()
        assert data["email"] == member_user.email
        assert data["firstName"] == member_user.first_name
        assert data["version"] == member_user.version
        assert response.headers.get("ETag") == f'"{member_user.version}"'

    def test_patch_member_profile_success(
        self,
        hotel_tenant: Tenant,
        member_user: User,
        member_session: tuple[str, str],
    ) -> None:
        """MBR-PRF-002 updates profile and preferences with valid If-Match."""
        mbr_token, csrf_token = member_session
        client = TenantClient(
            host="hotela.getstarehe.com",
            session_token=mbr_token,
            audience="member",
            csrf_token=csrf_token,
        )

        update_payload = {
            "firstName": "Wanjiku",
            "lastName": "Kamau",
            "phone": "+254711999888",
            "preferences": {"pillow": "feather", "dietary": ["vegetarian"]},
        }

        response = client.patch(
            "/api/v1/member/profile",
            data=update_payload,
            HTTP_IF_MATCH=f'"{member_user.version}"',
        )

        assert response.status_code == status.HTTP_200_OK
        data = cast(Any, response).json()
        assert data["firstName"] == "Wanjiku"
        assert data["preferences"]["pillow"] == "feather"
        assert data["version"] == member_user.version + 1
        assert response.headers.get("ETag") == f'"{member_user.version + 1}"'

    def test_patch_member_profile_precondition_failed_on_stale_etag(
        self,
        hotel_tenant: Tenant,
        member_user: User,
        member_session: tuple[str, str],
    ) -> None:
        """MBR-PRF-002 returns 412 PRECONDITION_FAILED when If-Match is stale."""
        mbr_token, csrf_token = member_session
        client = TenantClient(
            host="hotela.getstarehe.com",
            session_token=mbr_token,
            audience="member",
            csrf_token=csrf_token,
        )

        response = client.patch(
            "/api/v1/member/profile",
            data={"firstName": "Outdated"},
            HTTP_IF_MATCH='"999"',  # Mismatched ETag
        )

        assert response.status_code == status.HTTP_412_PRECONDITION_FAILED
        data = cast(Any, response).json()
        assert data["error"]["code"] == "PRECONDITION_FAILED"

    def test_patch_member_profile_precondition_required_when_if_match_missing(
        self,
        hotel_tenant: Tenant,
        member_user: User,
        member_session: tuple[str, str],
    ) -> None:
        """MBR-PRF-002 returns 428 PRECONDITION_REQUIRED when If-Match header is omitted."""
        mbr_token, csrf_token = member_session
        client = TenantClient(
            host="hotela.getstarehe.com",
            session_token=mbr_token,
            audience="member",
            csrf_token=csrf_token,
        )

        response = client.patch(
            "/api/v1/member/profile",
            data={"firstName": "Conflicted"},
        )

        assert response.status_code == status.HTTP_428_PRECONDITION_REQUIRED
        data = cast(Any, response).json()
        assert data["error"]["code"] == "PRECONDITION_REQUIRED"
