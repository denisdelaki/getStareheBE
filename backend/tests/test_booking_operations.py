"""Tests for Lodging Bookings & Reservations (PUB-BKG-001..003, ADM-BKG-001, ADM-BKG-004)."""

from datetime import date, timedelta
from typing import cast
from unittest.mock import patch

import pytest
from django.test import RequestFactory
from django.utils import timezone
from rest_framework import status

from booking.models import Booking
from catalog.models import Room, RoomType
from catalog.services import create_room, create_room_type
from core.audit.models import AuditEvent
from core.errors.catalog import InvalidStateTransitionError
from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from tenants.models import Tenant


@pytest.fixture
def hotel_room_type(hotel_tenant: Tenant) -> RoomType:
    return create_room_type(
        tenant_id=hotel_tenant.id,
        data={
            "name": "Oceanfront Luxury Suite",
            "slug": "oceanfront-luxury-suite",
            "description": "Private infinity pool and coastal reef views.",
            "base_occupancy": 2,
            "max_occupancy": 3,
            "base_price_minor": 2800000,  # KES 28,000
            "currency": "KES",
            "amenities": ["Infinity Pool", "Ocean View", "King Bed"],
            "images": ["https://images.unsplash.com/photo-1582719478250-c89cae4dc85b"],
            "is_published": True,
        },
    )


@pytest.fixture
def physical_room(hotel_tenant: Tenant, hotel_room_type: RoomType) -> Room:
    return create_room(
        tenant_id=hotel_tenant.id,
        data={
            "room_type_id": hotel_room_type.id,
            "room_number": "Suite 101",
            "floor": "1",
            "status": "available",
            "notes": "Premium suite with ocean panorama",
        },
    )


@pytest.fixture
def hotel_staff(hotel_tenant: Tenant) -> User:
    return User.objects.create_user(
        email="reception@serena.com",
        password="FrontDeskPass123!",
        first_name="FrontDesk",
        last_name="Supervisor",
        audience="admin",
        role="manager",
        tenant=hotel_tenant,
        is_staff=True,
    )


@pytest.fixture
def hotel_staff_client(hotel_staff: User, rf: RequestFactory) -> TenantClient:
    req = rf.get("/")
    _, raw_token, csrf_token = create_session(hotel_staff, audience="admin", request=req)
    return TenantClient(
        host="hotela.getstarehe.com",
        session_token=raw_token,
        audience="admin",
        csrf_token=csrf_token,
    )


@pytest.mark.django_db
class TestBookingOperations:
    """Tests PUB-BKG-001, PUB-BKG-002, PUB-BKG-003, ADM-BKG-001, ADM-BKG-004."""

    def test_public_stay_quotation_math(
        self,
        hotel_tenant: Tenant,
        hotel_room_type: RoomType,
    ) -> None:
        """
        PUB-BKG-001 computes authoritative stay quotation with 18% statutory tax math.
        3 nights @ KES 28,000 (2,800,000 minor) + add-ons KES 12,500 (1,250,000 minor).
        Subtotal: 8,400,000 + 1,250,000 = 9,650,000 minor.
        Tax (18%): round(9,650,000 * 0.18) = 1,737,000 minor.
        Total: 9,650,000 + 1,737,000 = 11,387,000 minor.
        """
        client = TenantClient(host="hotela.getstarehe.com")
        check_in = date.today() + timedelta(days=10)
        check_out = date.today() + timedelta(days=13)

        payload = {
            "roomSlug": hotel_room_type.slug,
            "checkIn": str(check_in),
            "checkOut": str(check_out),
            "guests": {"adults": 2, "children": 0},
            "addOns": [
                {"id": "airport-transfer", "title": "Airport Transfer", "priceMinor": 750000},
                {"id": "sunset-cruise", "title": "Sunset Dhow", "priceMinor": 500000},
            ],
        }

        res = client.post("/api/v1/public/bookings/quote", data=payload)
        assert res.status_code == status.HTTP_200_OK
        data = res.data
        assert data["roomSlug"] == hotel_room_type.slug
        assert data["nights"] == 3
        pricing = data["pricing"]
        assert pricing["nightlyRateMinor"] == 2800000
        assert pricing["roomTotalMinor"] == 8400000
        assert pricing["addOnsTotalMinor"] == 1250000
        assert pricing["taxMinor"] == 1737000
        assert pricing["totalAmountMinor"] == 11387000
        assert pricing["currency"] == "KES"
        assert "113,870" in pricing["displayTotal"]

    def test_public_stay_quotation_rejects_invalid_dates(
        self,
        hotel_tenant: Tenant,
        hotel_room_type: RoomType,
    ) -> None:
        """PUB-BKG-001 rejects check-out on or before check-in."""
        client = TenantClient(host="hotela.getstarehe.com")
        check_in = date.today() + timedelta(days=10)
        check_out = check_in  # 0 nights

        payload = {
            "roomSlug": hotel_room_type.slug,
            "checkIn": str(check_in),
            "checkOut": str(check_out),
        }
        res = client.post("/api/v1/public/bookings/quote", data=payload)
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_public_booking_capability_disabled_for_dining_only(
        self,
        dining_tenant: Tenant,
    ) -> None:
        """PUB-BKG-001 & PUB-BKG-002 return 403 CAPABILITY_DISABLED for dining property."""
        client = TenantClient(host="dining.getstarehe.com")
        payload = {
            "roomSlug": "any-room",
            "checkIn": str(date.today() + timedelta(days=5)),
            "checkOut": str(date.today() + timedelta(days=7)),
        }
        res = client.post("/api/v1/public/bookings/quote", data=payload)
        assert res.status_code == status.HTTP_403_FORBIDDEN
        data = res.json()
        assert data["error"]["code"] == "CAPABILITY_DISABLED"

    def test_public_booking_creation_hold_and_access_token(
        self,
        hotel_tenant: Tenant,
        hotel_room_type: RoomType,
        physical_room: Room,
    ) -> None:
        """
        PUB-BKG-002 creates confirmed reservation hold:
        - Issues unguessable 128-bit access token.
        - Emits reference e.g. SH-YYYY-0001.
        - Calculates 18% Kenya tax.
        - Returns Location and ETag headers.
        """
        client = TenantClient(host="hotela.getstarehe.com")
        check_in = date.today() + timedelta(days=14)
        check_out = date.today() + timedelta(days=16)

        payload = {
            "roomSlug": hotel_room_type.slug,
            "checkIn": str(check_in),
            "checkOut": str(check_out),
            "guests": {"adults": 2, "children": 1},
            "guestDetails": {
                "firstName": "Amelia",
                "lastName": "Reed",
                "email": "amelia.reed@example.com",
                "phone": "+254700123456",
                "specialRequests": "Ocean view, high floor",
            },
            "addOns": [
                {"id": "champagne", "title": "Chilled Champagne", "priceMinor": 850000},
            ],
        }

        # 2 nights @ 2,800,000 = 5,600,000 + 850,000 add-ons = 6,450,000 subtotal
        # Tax (18%): round(6,450,000 * 0.18) = 1,161,000
        # Total: 6,450,000 + 1,161,000 = 7,611,000 minor
        res = client.post("/api/v1/public/bookings", data=payload)
        assert res.status_code == status.HTTP_201_CREATED
        data = res.data
        assert data["reference"].startswith("SH-")
        assert len(data["accessToken"]) >= 32
        assert data["status"] == "confirmed"
        assert data["nights"] == 2
        assert data["roomSlug"] == hotel_room_type.slug
        pricing = data["pricing"]
        assert pricing["roomTotalMinor"] == 5600000
        assert pricing["totalAmountMinor"] == 7611000
        assert res.headers["Location"].startswith("/api/v1/public/bookings/SH-")
        assert res.headers["ETag"] == '"1"'

        # PUB-BKG-003: Public retrieval by reference & token
        ref = data["reference"]
        token = data["accessToken"]

        # Valid token succeeds
        res_get = client.get(f"/api/v1/public/bookings/{ref}?token={token}")
        assert res_get.status_code == status.HTTP_200_OK
        assert res_get.data["reference"] == ref
        assert res_get.data["pricing"]["totalAmountMinor"] == 7611000
        assert res_get.headers["ETag"] == '"1"'

        # Missing / invalid token fails (prevents sequential reference scraping)
        res_leaked = client.get(f"/api/v1/public/bookings/{ref}?token=invalid_token")
        assert res_leaked.status_code == status.HTTP_404_NOT_FOUND

    def test_public_booking_rejects_unavailable_room(
        self,
        hotel_tenant: Tenant,
        hotel_room_type: RoomType,
        physical_room: Room,
    ) -> None:
        """PUB-BKG-002 returns 409 ROOM_UNAVAILABLE when all units are booked."""
        client = TenantClient(host="hotela.getstarehe.com")
        check_in = date.today() + timedelta(days=20)
        check_out = date.today() + timedelta(days=25)

        # First booking occupies the only physical room
        Booking.unscoped.create(
            tenant_id=hotel_tenant.id,
            reference="SH-2026-OCCUPIED",
            access_token="token_occupied",
            room_type=hotel_room_type,
            room_title=hotel_room_type.name,
            room_slug=hotel_room_type.slug,
            check_in=check_in,
            check_out=check_out,
            nights=5,
            adults=2,
            guest_first_name="Existing",
            guest_last_name="Guest",
            guest_email="existing@example.com",
            status="confirmed",
            nightly_rate_minor=2800000,
            room_total_minor=14000000,
            subtotal_minor=14000000,
            tax_minor=2520000,
            total_minor=16520000,
        )

        payload = {
            "roomSlug": hotel_room_type.slug,
            "checkIn": str(check_in),
            "checkOut": str(check_out),
            "guests": {"adults": 2, "children": 0},
            "guestDetails": {
                "firstName": "Second",
                "lastName": "Guest",
                "email": "second@example.com",
            },
        }

        res = client.post("/api/v1/public/bookings", data=payload)
        assert res.status_code == status.HTTP_409_CONFLICT
        data = res.json()
        assert data["error"]["code"] == "ROOM_UNAVAILABLE"

    def test_admin_bookings_list_and_filters(
        self,
        hotel_tenant: Tenant,
        hotel_staff_client: TenantClient,
        hotel_room_type: RoomType,
    ) -> None:
        """ADM-BKG-001 lists stay reservations and filters by status."""
        check_in = date.today() + timedelta(days=5)
        check_out = date.today() + timedelta(days=8)

        Booking.unscoped.create(
            tenant_id=hotel_tenant.id,
            reference="SH-2026-TEST-LIST",
            access_token="token_test_list",
            room_type=hotel_room_type,
            room_title=hotel_room_type.name,
            room_slug=hotel_room_type.slug,
            check_in=check_in,
            check_out=check_out,
            nights=3,
            adults=2,
            guest_first_name="Wanjiku",
            guest_last_name="Karanja",
            guest_email="wanjiku@example.com",
            status="confirmed",
            nightly_rate_minor=2800000,
            room_total_minor=8400000,
            subtotal_minor=8400000,
            tax_minor=1512000,
            total_minor=9912000,
        )

        res = hotel_staff_client.get("/api/v1/admin/bookings")
        assert res.status_code == status.HTTP_200_OK
        data = res.data
        assert "items" in data
        assert len(data["items"]) >= 1

        # Filter by status
        res_confirmed = hotel_staff_client.get("/api/v1/admin/bookings?status=confirmed")
        assert res_confirmed.status_code == status.HTTP_200_OK
        assert len(res_confirmed.data["items"]) >= 1

    def test_admin_check_in_arrival_ceremony(
        self,
        hotel_tenant: Tenant,
        hotel_staff_client: TenantClient,
        hotel_room_type: RoomType,
        physical_room: Room,
    ) -> None:
        """
        ADM-BKG-004 tests guest check-in arrival ceremony:
        - Assigns physical room unit.
        - Transitions room status to 'occupied'.
        - Enforces If-Match concurrency.
        """
        booking = cast(
            Booking,
            Booking.unscoped.create(
                tenant_id=hotel_tenant.id,
                reference="SH-2026-CHECKIN-TEST",
                access_token="token_checkin",
                room_type=hotel_room_type,
                room_title=hotel_room_type.name,
                room_slug=hotel_room_type.slug,
                check_in=date.today(),
                check_out=date.today() + timedelta(days=2),
                nights=2,
                adults=2,
                guest_first_name="Juma",
                guest_last_name="Mwangi",
                guest_email="juma@example.com",
                status="confirmed",
                nightly_rate_minor=2800000,
                room_total_minor=5600000,
                subtotal_minor=5600000,
                tax_minor=1008000,
                total_minor=6608000,
            ),
        )

        # 1. Missing If-Match raises 428
        res_missing = hotel_staff_client.post(
            f"/api/v1/admin/bookings/{booking.id}/check-in",
            data={"roomId": str(physical_room.id)},
        )
        assert res_missing.status_code == status.HTTP_428_PRECONDITION_REQUIRED

        # 2. Stale ETag raises 412
        res_stale = hotel_staff_client.post(
            f"/api/v1/admin/bookings/{booking.id}/check-in",
            data={"roomId": str(physical_room.id)},
            HTTP_IF_MATCH='"999"',
        )
        assert res_stale.status_code == status.HTTP_412_PRECONDITION_FAILED

        # 3. Valid If-Match succeeds
        res_ok = hotel_staff_client.post(
            f"/api/v1/admin/bookings/{booking.id}/check-in",
            data={"roomId": str(physical_room.id)},
            HTTP_IF_MATCH='"1"',
        )
        assert res_ok.status_code == status.HTTP_200_OK
        data = res_ok.data
        assert data["status"] == "checked_in"
        assert data["roomNumber"] == physical_room.room_number
        assert data["version"] == 2
        assert res_ok.headers["ETag"] == '"2"'

        # Verify physical room is now occupied
        physical_room.refresh_from_db()
        assert physical_room.status == "occupied"


@pytest.fixture
def stay(physical_room: Room, member_user: User) -> Booking:
    booking: Booking = Booking.unscoped.create(
        tenant_id=physical_room.tenant_id,
        reference="SH-CHECKOUT",
        access_token="public-stay-token",
        room_type=physical_room.room_type,
        room_title=physical_room.room_type.name,
        room_slug=physical_room.room_type.slug,
        check_in=date.today(),
        check_out=date.today() + timedelta(days=2),
        nights=2,
        guest_first_name="Guest",
        guest_last_name="Example",
        guest_email=member_user.email,
        status="confirmed",
    )
    return booking


@pytest.fixture
def stay_code(stay: Booking, physical_room: Room, hotel_staff_client: TenantClient) -> str:
    res = hotel_staff_client.post(
        f"/api/v1/admin/bookings/{stay.id}/check-in",
        data={"roomId": str(physical_room.id)},
        HTTP_IF_MATCH=stay.get_etag(),
    )
    assert res.status_code == 200
    assert "no-store" in res["Cache-Control"]
    stay.refresh_from_db()
    physical_room.refresh_from_db()
    assert res.data["roomId"] == str(physical_room.id)
    assert res.data["roomVersion"] == physical_room.version
    assert res.data["roomStatus"] == "occupied"
    code = res.data["linkCode"]
    assert code and stay.link_code_digest and code != stay.link_code_digest
    assert "linkCode" not in hotel_staff_client.get("/api/v1/admin/bookings").data["items"][0]
    return str(code)


MEMBER_STAYS = "/api/v1/member/bookings"


@pytest.mark.django_db
class TestStayCheckout:
    def test_front_desk_checkout(
        self,
        stay: Booking,
        stay_code: str,
        physical_room: Room,
        hotel_staff_client: TenantClient,
        authenticated_member_client: TenantClient,
        hotel_staff: User,
    ) -> None:
        other = create_room(
            tenant_id=stay.tenant_id,
            data={"room_type_id": stay.room_type_id, "room_number": "Suite 102"},
        )
        url = f"/api/v1/admin/bookings/{stay.id}/check-out"
        res = hotel_staff_client.post(url, data={"roomId": str(other.pk)}, HTTP_IF_MATCH='"2"')
        assert res.status_code == 200
        assert res["ETag"] == '"3"'
        assert res.data["status"] == "checked_out"
        assert res.data["roomStatus"] == "cleaning"
        assert res.data["roomVersion"] == 3
        stay.refresh_from_db()
        physical_room.refresh_from_db()
        other.refresh_from_db()
        assert stay.status == "checked_out" and stay.version == 3
        assert stay.assigned_room_id == physical_room.id
        assert physical_room.status == "cleaning" and physical_room.version == 3
        assert other.status == "available" and other.version == 1
        assert not stay.link_code_digest and not stay.link_code_expires_at
        assert (
            AuditEvent.objects.filter(
                action="booking.checked_out", user_id=hotel_staff.id, resource_id=str(stay.pk)
            ).count()
            == 1
        )
        assert AuditEvent.objects.filter(
            action="catalog.room.status_updated",
            resource_id=str(physical_room.pk),
            changes__new_status="cleaning",
        ).exists()
        link = authenticated_member_client.post(f"{MEMBER_STAYS}/link", {"code": stay_code})
        assert link.status_code == 400
        manual = f"/api/v1/admin/rooms/{physical_room.id}/status"
        assert (
            hotel_staff_client.patch(
                manual, {"status": "available"}, HTTP_IF_MATCH='"2"'
            ).status_code
            == 412
        )
        assert (
            hotel_staff_client.patch(
                manual, {"status": "available"}, HTTP_IF_MATCH='"3"'
            ).status_code
            == 200
        )
        assert hotel_staff_client.post(url, HTTP_IF_MATCH='"2"').status_code == 412
        assert hotel_staff_client.post(url, HTTP_IF_MATCH='"3"').status_code == 422
        physical_room.refresh_from_db()
        assert physical_room.status == "available"

    def test_only_linked_member_can_check_out(
        self,
        stay: Booking,
        stay_code: str,
        physical_room: Room,
        hotel_staff_client: TenantClient,
        authenticated_member_client: TenantClient,
        member_user: User,
        hotel_tenant: Tenant,
    ) -> None:
        client = authenticated_member_client
        url = f"{MEMBER_STAYS}/{stay.id}/check-out"
        assert client.get(MEMBER_STAYS).data["items"] == []
        assert client.post(url, HTTP_IF_MATCH='"2"').status_code == 404
        link = client.post(f"{MEMBER_STAYS}/link", {"code": stay_code.lower().replace("-", "")})
        assert link.status_code == 200
        assert link.data["status"] == "checked_in"
        assert link.data["version"] == 3
        assert client.get(MEMBER_STAYS).data["items"] == [link.data]
        assert not {"guestEmail", "accessToken", "linkCode", "memberId"}.intersection(link.data)
        assert client.post(f"{MEMBER_STAYS}/link", {"code": stay_code}).status_code == 400
        stranger = User.objects.create_user(
            email="another@example.com", audience="member", tenant=hotel_tenant
        )
        _, token, csrf = create_session(
            stranger, audience="member", request=RequestFactory().get("/")
        )
        other = TenantClient(
            host="hotela.getstarehe.com", session_token=token, audience="member", csrf_token=csrf
        )
        assert other.get(MEMBER_STAYS).data["items"] == []
        assert other.post(url, HTTP_IF_MATCH='"3"').status_code == 404
        admin_url = f"/api/v1/admin/bookings/{stay.id}"
        assert (
            hotel_staff_client.post(f"{admin_url}/link-code", HTTP_IF_MATCH='"3"').status_code
            == 422
        )
        assert client.post(url).status_code == 428
        assert client.post(url, HTTP_IF_MATCH='"2"').status_code == 412
        res = client.post(url, HTTP_IF_MATCH=link["ETag"])
        assert res.status_code == 200 and res["ETag"] == '"4"'
        assert client.get(MEMBER_STAYS).data["items"][0]["status"] == "checked_out"
        assert (
            hotel_staff_client.post(f"{admin_url}/check-out", HTTP_IF_MATCH='"3"').status_code
            == 412
        )
        physical_room.refresh_from_db()
        assert physical_room.status == "cleaning" and physical_room.version == 3
        assert AuditEvent.objects.filter(
            action="booking.checked_out", user_id=member_user.pk
        ).exists()

    def test_replace_expired_code_and_tenant_isolation(
        self,
        stay: Booking,
        stay_code: str,
        hotel_staff_client: TenantClient,
        authenticated_member_client: TenantClient,
        other_tenant: Tenant,
    ) -> None:
        client = authenticated_member_client
        link = f"{MEMBER_STAYS}/link"
        Booking.unscoped.filter(pk=stay.pk).update(link_code_expires_at=timezone.now())
        assert client.post(link, {"code": stay_code}).status_code == 400
        code_url = f"/api/v1/admin/bookings/{stay.id}/link-code"
        res = hotel_staff_client.post(code_url, HTTP_IF_MATCH='"2"')
        assert res.status_code == 200
        new_code = res.data["linkCode"]
        assert new_code != stay_code
        assert client.post(link, {"code": stay_code}).status_code == 400
        stranger = User.objects.create_user(
            email=stay.guest_email, audience="member", tenant=other_tenant
        )
        _, token, csrf = create_session(
            stranger, audience="member", request=RequestFactory().get("/")
        )
        other = TenantClient(
            host="hotelb.getstarehe.com", session_token=token, audience="member", csrf_token=csrf
        )
        assert other.post(link, {"code": new_code}).status_code == 400
        assert client.post(link, {"code": new_code}).status_code == 200

    def test_guards_and_rollback(
        self,
        stay: Booking,
        stay_code: str,
        physical_room: Room,
        hotel_staff_client: TenantClient,
        hotel_staff: User,
    ) -> None:
        url = f"/api/v1/admin/bookings/{stay.id}/check-out"
        assert hotel_staff_client.post(url).status_code == 428
        assert hotel_staff_client.post(url, HTTP_IF_MATCH='"1"').status_code == 412
        assert hotel_staff_client.post(url, HTTP_IF_MATCH="*").status_code == 412
        with patch(
            "booking.services.enqueue_outbox_message", side_effect=InvalidStateTransitionError
        ):
            assert hotel_staff_client.post(url, HTTP_IF_MATCH='"2"').status_code == 422
        hotel_staff.role = "staff"
        hotel_staff.save()
        assert hotel_staff_client.post(url, HTTP_IF_MATCH='"2"').status_code == 403
        stay.refresh_from_db()
        physical_room.refresh_from_db()
        assert stay.status == "checked_in" and stay.version == 2
        assert physical_room.status == "occupied" and physical_room.version == 2
        assert not AuditEvent.objects.filter(action="booking.checked_out").exists()

    def test_missing_or_foreign_room_rejected(
        self,
        stay: Booking,
        hotel_staff_client: TenantClient,
        other_tenant: Tenant,
    ) -> None:
        url = f"/api/v1/admin/bookings/{stay.id}/check-out"
        assert hotel_staff_client.post(url, HTTP_IF_MATCH='"1"').status_code == 422
        Booking.unscoped.filter(pk=stay.pk).update(status="checked_in")
        assert hotel_staff_client.post(url, HTTP_IF_MATCH='"1"').status_code == 422
        room_type = RoomType.unscoped.create(
            tenant_id=other_tenant.pk, name="Suite", slug="suite", base_price_minor=10000
        )
        foreign = Room.unscoped.create(
            tenant_id=other_tenant.pk, room_type=room_type, room_number="101", status="occupied"
        )
        Booking.unscoped.filter(pk=stay.pk).update(assigned_room=foreign)
        assert hotel_staff_client.post(url, HTTP_IF_MATCH='"1"').status_code == 422
        foreign.refresh_from_db()
        stay.refresh_from_db()
        assert foreign.status == "occupied" and stay.status == "checked_in"

    def test_cleaning_room_unavailable_at_check_in(
        self,
        stay: Booking,
        physical_room: Room,
        hotel_staff_client: TenantClient,
    ) -> None:
        Room.unscoped.filter(pk=physical_room.pk).update(status="cleaning")
        response = hotel_staff_client.post(
            f"/api/v1/admin/bookings/{stay.pk}/check-in",
            {"roomId": str(physical_room.id)},
            HTTP_IF_MATCH=stay.get_etag(),
        )
        assert response.status_code == 422
