"""Tests for Table Management and Table Reservations (PUB-DIN-004, ADM-TAB-001..004)."""

from datetime import date, timedelta
from typing import cast

import pytest
from django.test import RequestFactory
from rest_framework import status

from core.testing.client import TenantClient
from dining.models import DiningTable
from identity.models import User
from identity.services import create_session
from tenants.models import Tenant


@pytest.fixture
def dining_table(dining_tenant: Tenant) -> DiningTable:
    return cast(
        DiningTable,
        DiningTable.unscoped.create(
            tenant_id=dining_tenant.id,
            table_number="T-01",
            capacity=4,
            station="patio",
            status="available",
            qr_token="qr_token_patio_01",
            is_active=True,
        ),
    )


@pytest.fixture
def dining_staff(dining_tenant: Tenant) -> User:
    return User.objects.create_user(
        email="maitred@talisman.com",
        password="MaitreDPass123!",
        first_name="Maitre",
        last_name="D",
        audience="admin",
        role="manager",
        tenant=dining_tenant,
        is_staff=True,
    )


@pytest.fixture
def dining_staff_client(dining_staff: User, rf: RequestFactory) -> TenantClient:
    req = rf.get("/")
    _, raw_token, csrf_token = create_session(dining_staff, audience="admin", request=req)
    return TenantClient(
        host="dining.getstarehe.com",
        session_token=raw_token,
        audience="admin",
        csrf_token=csrf_token,
    )


@pytest.mark.django_db
class TestTableReservations:
    """Tests PUB-DIN-004, ADM-TAB-001, ADM-TAB-002, ADM-TAB-003, ADM-TAB-004."""

    def test_public_table_reservation_booking(
        self,
        dining_tenant: Tenant,
        dining_table: DiningTable,
    ) -> None:
        """
        PUB-DIN-004 books a table reservation:
        - Issues unguessable 128-bit access token.
        - Emits reference e.g. RES-YYYY-XXXX.
        - Sets Location and ETag headers.
        """
        client = TenantClient(host="dining.getstarehe.com")
        res_date = date.today() + timedelta(days=3)

        payload = {
            "customerName": "Wanjiku Karanja",
            "customerEmail": "wanjiku@example.com",
            "customerPhone": "+254711223344",
            "reservationDate": str(res_date),
            "slot": "19:30",
            "partySize": 4,
            "seatingArea": "patio",
            "specialRequests": "Birthday celebration, quiet corner",
            "tableId": str(dining_table.id),
        }

        res = client.post("/api/v1/public/dining/reservations", data=payload)
        assert res.status_code == status.HTTP_201_CREATED
        data = res.data
        assert data["reference"].startswith("RES-")
        assert len(data["accessToken"]) >= 32
        assert data["status"] == "confirmed"
        assert data["partySize"] == 4
        assert data["tableNumber"] == "T-01"
        assert res.headers["Location"].startswith("/api/v1/public/dining/reservations/RES-")
        assert res.headers["ETag"] == '"1"'

    def test_public_table_reservation_capability_disabled(
        self,
        hotel_tenant: Tenant,
    ) -> None:
        """PUB-DIN-004 returns 403 CAPABILITY_DISABLED for properties without tableReservations."""
        client = TenantClient(host="hotela.getstarehe.com")
        payload = {
            "customerName": "Guest",
            "customerEmail": "guest@example.com",
            "reservationDate": str(date.today() + timedelta(days=2)),
            "slot": "20:00",
            "partySize": 2,
        }
        res = client.post("/api/v1/public/dining/reservations", data=payload)
        assert res.status_code == status.HTTP_403_FORBIDDEN
        data = res.json()
        assert data["error"]["code"] == "CAPABILITY_DISABLED"

    def test_admin_tables_list_and_filters(
        self,
        dining_tenant: Tenant,
        dining_staff_client: TenantClient,
        dining_table: DiningTable,
    ) -> None:
        """ADM-TAB-001 lists restaurant tables and filters by station."""
        res = dining_staff_client.get("/api/v1/admin/tables")
        assert res.status_code == status.HTTP_200_OK
        data = res.data
        assert "items" in data
        assert len(data["items"]) >= 1
        t = data["items"][0]
        assert t["tableNumber"] == "T-01"
        assert t["status"] == "available"
        assert t["capacity"] == 4

        # Filter by station
        res_patio = dining_staff_client.get("/api/v1/admin/tables?station=patio")
        assert res_patio.status_code == status.HTTP_200_OK
        assert len(res_patio.data["items"]) >= 1

    def test_admin_table_status_update_with_concurrency(
        self,
        dining_tenant: Tenant,
        dining_staff_client: TenantClient,
        dining_table: DiningTable,
    ) -> None:
        """
        ADM-TAB-002 updates table occupancy status (available -> occupied)
        with strict optimistic concurrency.
        """
        # 1. Missing If-Match raises 428
        res_missing = dining_staff_client.patch(
            f"/api/v1/admin/tables/{dining_table.id}/status",
            data={"status": "occupied"},
        )
        assert res_missing.status_code == status.HTTP_428_PRECONDITION_REQUIRED

        # 2. Stale ETag raises 412
        res_stale = dining_staff_client.patch(
            f"/api/v1/admin/tables/{dining_table.id}/status",
            data={"status": "occupied"},
            HTTP_IF_MATCH='"999"',
        )
        assert res_stale.status_code == status.HTTP_412_PRECONDITION_FAILED

        # 3. Valid If-Match succeeds
        res_ok = dining_staff_client.patch(
            f"/api/v1/admin/tables/{dining_table.id}/status",
            data={"status": "occupied"},
            HTTP_IF_MATCH='"1"',
        )
        assert res_ok.status_code == status.HTTP_200_OK
        assert res_ok.data["status"] == "occupied"
        assert res_ok.data["version"] == 2
        assert res_ok.headers["ETag"] == '"2"'

    def test_admin_table_reservations_list_and_create(
        self,
        dining_tenant: Tenant,
        dining_staff_client: TenantClient,
        dining_table: DiningTable,
    ) -> None:
        """ADM-TAB-003 and ADM-TAB-004 test staff listing and manual booking."""
        res_date = date.today() + timedelta(days=5)

        # 1. Staff creates reservation
        payload = {
            "customerName": "Amina Mohamed",
            "customerEmail": "amina@example.com",
            "customerPhone": "+254722334455",
            "reservationDate": str(res_date),
            "slot": "20:00",
            "partySize": 2,
            "seatingArea": "patio",
            "specialRequests": "Anniversary table",
            "tableId": str(dining_table.id),
        }
        create_res = dining_staff_client.post("/api/v1/admin/reservations", data=payload)
        assert create_res.status_code == status.HTTP_201_CREATED
        assert create_res.data["customerName"] == "Amina Mohamed"
        assert create_res.data["tableNumber"] == "T-01"

        # 2. Staff lists reservations
        list_res = dining_staff_client.get(f"/api/v1/admin/reservations?date={res_date}")
        assert list_res.status_code == status.HTTP_200_OK
        data = list_res.data
        assert "items" in data
        assert len(data["items"]) >= 1

    def test_admin_table_tenant_isolation(
        self,
        hotel_tenant: Tenant,
        dining_tenant: Tenant,
        dining_table: DiningTable,
        rf: RequestFactory,
    ) -> None:
        """Hotel staff cannot view or update tables belonging to dining tenant."""
        hotel_staff = User.objects.create_user(
            email="hotelmanager2@serena.com",
            password="HotelPass123!",
            first_name="Hotel",
            last_name="Manager",
            audience="admin",
            role="manager",
            tenant=hotel_tenant,
            is_staff=True,
        )
        req = rf.get("/")
        _, raw_token, csrf_token = create_session(hotel_staff, audience="admin", request=req)
        hotel_client = TenantClient(
            host="hotela.getstarehe.com",
            session_token=raw_token,
            audience="admin",
            csrf_token=csrf_token,
        )

        # Attempt to patch dining table -> 403 (Capability disabled on hotel) or 404
        res = hotel_client.patch(
            f"/api/v1/admin/tables/{dining_table.id}/status",
            data={"status": "occupied"},
            HTTP_IF_MATCH='"1"',
        )
        assert res.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]
