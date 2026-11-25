"""Tests for Dining Orders and Kitchen Kanban (PUB-DIN-002, 003, 005, ADM-KIT-001, 002)."""

from typing import cast

import pytest
from django.test import RequestFactory
from rest_framework import status

from core.testing.client import TenantClient
from dining.models import DiningTable, MenuCategory, MenuItem
from identity.models import User
from identity.services import create_session
from tenants.models import Tenant


@pytest.fixture
def dining_category(dining_tenant: Tenant) -> MenuCategory:
    return cast(
        MenuCategory,
        MenuCategory.unscoped.create(
            tenant_id=dining_tenant.id,
            name="Main Courses",
            slug="main-courses",
            description="Entrees and specialties",
            display_order=1,
            is_active=True,
        ),
    )


@pytest.fixture
def snapper_dish(dining_tenant: Tenant, dining_category: MenuCategory) -> MenuItem:
    return cast(
        MenuItem,
        MenuItem.unscoped.create(
            tenant_id=dining_tenant.id,
            category=dining_category,
            name="Swahili Coconut Snapper",
            slug="swahili-coconut-snapper",
            description="Coastal coconut reduction",
            price_minor=240000,  # KES 2,400
            currency="KES",
            station="kitchen",
            dietary_tags=["pescatarian"],
            is_available=True,
        ),
    )


@pytest.fixture
def cocktail_dish(dining_tenant: Tenant, dining_category: MenuCategory) -> MenuItem:
    return cast(
        MenuItem,
        MenuItem.unscoped.create(
            tenant_id=dining_tenant.id,
            category=dining_category,
            name="Diani Breeze Cocktail",
            slug="diani-breeze-cocktail",
            description="Rum and fresh passion fruit",
            price_minor=95000,  # KES 950
            currency="KES",
            station="bar",
            dietary_tags=["vegan"],
            is_available=True,
        ),
    )


@pytest.fixture
def dining_table(dining_tenant: Tenant) -> DiningTable:
    return cast(
        DiningTable,
        DiningTable.unscoped.create(
            tenant_id=dining_tenant.id,
            table_number="T-12",
            capacity=4,
            station="terrace",
            qr_token="qr_test_secret_token_terrace_12",
            is_active=True,
        ),
    )


@pytest.fixture
def dining_staff(dining_tenant: Tenant) -> User:
    return User.objects.create_user(
        email="chef@talisman.com",
        password="KitchenPass123!",
        first_name="Kitchen",
        last_name="Manager",
        audience="admin",
        role="manager",
        tenant=dining_tenant,
        is_staff=True,
    )


@pytest.fixture
def staff_client(dining_staff: User, rf: RequestFactory) -> TenantClient:
    req = rf.get("/")
    _, raw_token, csrf_token = create_session(dining_staff, audience="admin", request=req)
    return TenantClient(
        host="dining.getstarehe.com",
        session_token=raw_token,
        audience="admin",
        csrf_token=csrf_token,
    )


@pytest.mark.django_db
class TestDiningTableQrAndOrders:
    """Tests PUB-DIN-005, PUB-DIN-002, PUB-DIN-003, ADM-KIT-001, ADM-KIT-002."""

    def test_public_table_qr_resolution_success(
        self,
        dining_tenant: Tenant,
        dining_table: DiningTable,
    ) -> None:
        """PUB-DIN-005 resolves table number and station from scanned QR code token."""
        client = TenantClient(host="dining.getstarehe.com")
        res = client.get(f"/api/v1/public/dining/tables/{dining_table.qr_token}")
        assert res.status_code == status.HTTP_200_OK
        data = res.data
        assert data["tableNumber"] == "T-12"
        assert data["capacity"] == 4
        assert data["station"] == "terrace"
        assert res.headers["Cache-Control"] == "no-cache, no-store, must-revalidate"

    def test_public_table_qr_resolution_unknown_token(self, dining_tenant: Tenant) -> None:
        """PUB-DIN-005 returns 404 for unknown QR code token."""
        client = TenantClient(host="dining.getstarehe.com")
        res = client.get("/api/v1/public/dining/tables/non_existent_token")
        assert res.status_code == status.HTTP_404_NOT_FOUND

    def test_public_table_qr_capability_disabled(
        self,
        hotel_tenant: Tenant,
        dining_table: DiningTable,
    ) -> None:
        """PUB-DIN-005 returns 403 CAPABILITY_DISABLED if property lacks qrTableOrdering."""
        client = TenantClient(host="hotela.getstarehe.com")
        res = client.get(f"/api/v1/public/dining/tables/{dining_table.qr_token}")
        assert res.status_code == status.HTTP_403_FORBIDDEN
        data = res.json()
        assert data["error"]["code"] == "CAPABILITY_DISABLED"

    def test_public_dining_order_placement_and_tax_math(
        self,
        dining_tenant: Tenant,
        dining_table: DiningTable,
        snapper_dish: MenuItem,
        cocktail_dish: MenuItem,
    ) -> None:
        """
        PUB-DIN-002 places order, generates sequential ID + unguessable tracking token,
        and accurately calculates 18% statutory Kenya tax (16% VAT + 2% Catering Levy).
        """
        client = TenantClient(host="dining.getstarehe.com")
        payload = {
            "fulfillment": "dine_in",
            "tableId": str(dining_table.id),
            "customerName": "Wanjiku Karanja",
            "specialInstructions": "Allergies: no shellfish. Extra lime please.",
            "items": [
                {
                    "menuItemId": str(snapper_dish.id),
                    "quantity": 2,
                    "specialNotes": "Medium spice",
                },
                {
                    "menuItemId": str(cocktail_dish.id),
                    "quantity": 1,
                    "specialNotes": "Extra ice",
                },
            ],
        }

        # Subtotal: 2 * 240,000 + 1 * 95,000 = 480,000 + 95,000 = 575,000 minor
        # Tax (18%): round(575,000 * 0.18) = 103,500 minor
        # Total: 575,000 + 103,500 = 678,500 minor
        res = client.post("/api/v1/public/dining/orders", data=payload)
        assert res.status_code == status.HTTP_201_CREATED
        data = res.data
        assert data["sequentialId"].startswith("ORD-")
        assert len(data["trackingToken"]) >= 32
        assert data["fulfillment"] == "dine_in"
        assert data["status"] == "received"
        assert data["subtotalMinor"] == 575000
        assert data["taxMinor"] == 103500
        assert data["totalMinor"] == 678500
        assert data["currency"] == "KES"
        assert len(data["items"]) == 2
        assert res.headers["ETag"] == '"1"'

        # PUB-DIN-003: Track placed order by unguessable tracking token
        tracking_token = data["trackingToken"]
        track_res = client.get(f"/api/v1/public/dining/orders/{tracking_token}")
        assert track_res.status_code == status.HTTP_200_OK
        track_data = track_res.data
        assert track_data["trackingToken"] == tracking_token
        assert track_data["status"] == "received"
        assert track_data["totalMinor"] == 678500

    def test_public_dining_order_placement_rejects_unavailable_item(
        self,
        dining_tenant: Tenant,
        dining_category: MenuCategory,
    ) -> None:
        """PUB-DIN-002 rejects ordering unavailable 86'd items with 400 validation error."""
        unavailable_dish = MenuItem.unscoped.create(
            tenant_id=dining_tenant.id,
            category=dining_category,
            name="86ed Lobster Thermidor",
            slug="lobster-thermidor",
            price_minor=450000,
            currency="KES",
            station="kitchen",
            is_available=False,
        )
        client = TenantClient(host="dining.getstarehe.com")
        payload = {
            "fulfillment": "dine_in",
            "items": [{"menuItemId": str(unavailable_dish.id), "quantity": 1}],
        }
        res = client.post("/api/v1/public/dining/orders", data=payload)
        assert res.status_code == status.HTTP_400_BAD_REQUEST

    def test_admin_kitchen_kanban_active_orders_and_filtering(
        self,
        dining_tenant: Tenant,
        staff_client: TenantClient,
        snapper_dish: MenuItem,
        cocktail_dish: MenuItem,
    ) -> None:
        """ADM-KIT-001 lists active kitchen orders and filters by station."""
        # Create an order
        pub_client = TenantClient(host="dining.getstarehe.com")
        payload = {
            "fulfillment": "takeaway",
            "customerName": "Juma Mwangi",
            "items": [
                {"menuItemId": str(snapper_dish.id), "quantity": 1},
                {"menuItemId": str(cocktail_dish.id), "quantity": 2},
            ],
        }
        create_res = pub_client.post("/api/v1/public/dining/orders", data=payload)
        assert create_res.status_code == status.HTTP_201_CREATED

        # Staff lists all active kitchen orders
        res = staff_client.get("/api/v1/admin/kitchen/orders")
        assert res.status_code == status.HTTP_200_OK
        data = res.data
        assert "items" in data
        assert len(data["items"]) >= 1

        # Filter by station
        res_bar = staff_client.get("/api/v1/admin/kitchen/orders?station=bar")
        assert res_bar.status_code == status.HTTP_200_OK
        assert len(res_bar.data["items"]) >= 1

    def test_admin_kitchen_status_transition_matrix(
        self,
        dining_tenant: Tenant,
        staff_client: TenantClient,
        snapper_dish: MenuItem,
    ) -> None:
        """
        ADM-KIT-002 tests the fulfillment state machine:
        - Valid transition increments version and returns 200.
        - Invalid transition returns 422 INVALID_STATE_TRANSITION.
        - Missing If-Match returns 428 PRECONDITION_REQUIRED.
        - Mismatched If-Match returns 412 PRECONDITION_FAILED.
        """
        pub_client = TenantClient(host="dining.getstarehe.com")
        payload = {
            "fulfillment": "dine_in",
            "customerName": "Njoroge Kamau",
            "items": [{"menuItemId": str(snapper_dish.id), "quantity": 1}],
        }
        create_res = pub_client.post("/api/v1/public/dining/orders", data=payload)
        assert create_res.status_code == status.HTTP_201_CREATED
        order_id = create_res.data["id"]

        # 1. Missing If-Match raises 428
        res_missing = staff_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "preparing"},
        )
        assert res_missing.status_code == status.HTTP_428_PRECONDITION_REQUIRED

        # 2. Stale ETag raises 412
        res_stale = staff_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "preparing"},
            HTTP_IF_MATCH='"999"',
        )
        assert res_stale.status_code == status.HTTP_412_PRECONDITION_FAILED

        # 3. Invalid transition (received -> served on dine_in) raises 422
        res_invalid = staff_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "served"},
            HTTP_IF_MATCH='"1"',
        )
        assert res_invalid.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert res_invalid.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

        # 4. Valid transition: received -> preparing
        res_prep = staff_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "preparing"},
            HTTP_IF_MATCH='"1"',
        )
        assert res_prep.status_code == status.HTTP_200_OK
        assert res_prep.data["status"] == "preparing"
        assert res_prep.data["version"] == 2
        assert res_prep.headers["ETag"] == '"2"'

        # 5. Valid transition: preparing -> ready
        res_ready = staff_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "ready"},
            HTTP_IF_MATCH='"2"',
        )
        assert res_ready.status_code == status.HTTP_200_OK
        assert res_ready.data["status"] == "ready"
        assert res_ready.data["version"] == 3

        # 6. Valid transition: ready -> served
        res_served = staff_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "served"},
            HTTP_IF_MATCH='"3"',
        )
        assert res_served.status_code == status.HTTP_200_OK
        assert res_served.data["status"] == "served"

        # 7. Valid transition: served -> completed
        res_done = staff_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "completed"},
            HTTP_IF_MATCH='"4"',
        )
        assert res_done.status_code == status.HTTP_200_OK
        assert res_done.data["status"] == "completed"

    def test_admin_kitchen_tenant_isolation(
        self,
        hotel_tenant: Tenant,
        dining_tenant: Tenant,
        snapper_dish: MenuItem,
        rf: RequestFactory,
    ) -> None:
        """Staff from Hotel A cannot view or update orders belonging to Restaurant B."""
        # Place order at dining tenant
        pub_client = TenantClient(host="dining.getstarehe.com")
        create_res = pub_client.post(
            "/api/v1/public/dining/orders",
            data={
                "fulfillment": "dine_in",
                "items": [{"menuItemId": str(snapper_dish.id), "quantity": 1}],
            },
        )
        order_id = create_res.data["id"]

        # Hotel staff user
        hotel_staff = User.objects.create_user(
            email="hotelmanager@serena.com",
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

        # Attempt to patch dining tenant's order -> 404 NOT_FOUND
        patch_res = hotel_client.patch(
            f"/api/v1/admin/kitchen/orders/{order_id}/status",
            data={"status": "preparing"},
            HTTP_IF_MATCH='"1"',
        )
        assert patch_res.status_code == status.HTTP_404_NOT_FOUND
