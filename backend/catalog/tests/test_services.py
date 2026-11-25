"""Unit tests for catalog domain services and optimistic concurrency."""

from collections.abc import Generator

import pytest

from catalog.selectors import (
    get_published_room_by_slug,
    get_room_type_by_id,
    list_admin_room_types,
    list_published_rooms,
)
from catalog.services import create_room_type, update_room_type
from core.tenancy.context import clear_context, set_active_tenant_id
from tenants.models import Tenant


@pytest.fixture(autouse=True)
def bind_hotel_tenant_context(hotel_tenant: Tenant) -> Generator[None, None, None]:
    set_active_tenant_id(str(hotel_tenant.id))
    yield
    clear_context()


@pytest.mark.django_db
class TestCatalogDomainServices:
    def test_create_and_query_room_type(self, hotel_tenant: Tenant) -> None:
        room = create_room_type(
            tenant_id=hotel_tenant.id,
            data={
                "name": "Luxury Safari Tent",
                "slug": "luxury-safari-tent",
                "description": "Glamping under the African stars.",
                "base_occupancy": 2,
                "max_occupancy": 2,
                "base_price_minor": 1500000,
                "currency": "KES",
                "amenities": ["En-suite Bathroom", "Solar Power"],
                "is_published": True,
            },
        )

        assert room.id is not None
        assert room.version == 1
        assert room.slug == "luxury-safari-tent"

        # Selectors
        published = list_published_rooms(hotel_tenant.id)
        assert published.filter(slug="luxury-safari-tent").exists()

        fetched = get_published_room_by_slug(hotel_tenant.id, "luxury-safari-tent")
        assert fetched is not None
        assert fetched.id == room.id

        by_id = get_room_type_by_id(hotel_tenant.id, room.id)
        assert by_id is not None

    def test_update_room_type_increments_version(self, hotel_tenant: Tenant) -> None:
        room = create_room_type(
            tenant_id=hotel_tenant.id,
            data={
                "name": "Standard Room",
                "slug": "standard-room",
                "base_price_minor": 1000000,
                "currency": "KES",
            },
        )
        assert room.version == 1

        updated = update_room_type(
            room,
            data={"name": "Standard Room Refurbished", "base_price_minor": 1200000},
        )
        assert updated.version == 2
        assert updated.name == "Standard Room Refurbished"
        assert updated.base_price_minor == 1200000

    def test_admin_selector_includes_unpublished(self, hotel_tenant: Tenant) -> None:
        create_room_type(
            tenant_id=hotel_tenant.id,
            data={
                "name": "Draft Suite",
                "slug": "draft-suite",
                "base_price_minor": 900000,
                "is_published": False,
            },
        )

        admin_rooms = list_admin_room_types(hotel_tenant.id)
        assert admin_rooms.filter(slug="draft-suite").exists()

        public_rooms = list_published_rooms(hotel_tenant.id)
        assert not public_rooms.filter(slug="draft-suite").exists()
