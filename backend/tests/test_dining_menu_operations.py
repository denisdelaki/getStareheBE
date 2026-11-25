"""Tests for Dining Menu operations (PUB-DIN-001, ADM-MNU-001..003)."""

from typing import cast

import pytest
from rest_framework import status

from core.testing.client import TenantClient
from dining.models import MenuCategory, MenuItem
from tenants.models import Tenant


@pytest.fixture
def dining_menu_category(dining_tenant: Tenant) -> MenuCategory:
    return cast(
        MenuCategory,
        MenuCategory.unscoped.create(
            tenant_id=dining_tenant.id,
            name="Signature Mains",
            slug="signature-mains",
            description="Chef curated specialties",
            display_order=1,
            is_active=True,
        ),
    )


@pytest.fixture
def dining_menu_item(dining_tenant: Tenant, dining_menu_category: MenuCategory) -> MenuItem:
    return cast(
        MenuItem,
        MenuItem.unscoped.create(
            tenant_id=dining_tenant.id,
            category=dining_menu_category,
            name="Swahili Coconut Snapper",
            slug="swahili-coconut-snapper",
            description="Pan-seared red snapper in rich coastal coconut reduction",
            price_minor=240000,  # KES 2,400
            currency="KES",
            station="kitchen",
            dietary_tags=["pescatarian", "gluten_free"],
            allergens=["fish"],
            is_available=True,
        ),
    )


@pytest.mark.django_db
class TestDiningMenuOperations:
    """Tests PUB-DIN-001, ADM-MNU-001, ADM-MNU-002, ADM-MNU-003."""

    def test_public_dining_menu_grouped_by_category(
        self,
        dining_tenant: Tenant,
        dining_menu_item: MenuItem,
    ) -> None:
        """PUB-DIN-001 returns active menu items grouped by category with CDN caching."""
        client = TenantClient(host="dining.getstarehe.com")
        response = client.get("/api/v1/public/dining/menu")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert len(data) >= 1
        cat = data[0]
        assert cat["name"] == "Signature Mains"
        assert len(cat["items"]) >= 1
        dish = cat["items"][0]
        assert dish["name"] == "Swahili Coconut Snapper"
        assert dish["priceMinor"] == 240000
        assert "pescatarian" in dish["dietaryTags"]
        assert response.headers["Cache-Control"] == "public, max-age=60"
        assert "Vary" in response.headers

    def test_admin_list_menu_items(
        self,
        dining_tenant: Tenant,
        dining_menu_item: MenuItem,
        rf: object,
    ) -> None:
        """ADM-MNU-001 lists menu items with station and category metadata."""
        from django.test import RequestFactory

        from identity.models import User
        from identity.services import create_session

        staff = User.objects.create_user(
            email="headchef@talisman.com",
            password="KitchenPass123!",
            first_name="Chef",
            last_name="Otieno",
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

        response = client.get("/api/v1/admin/menu/items")
        assert response.status_code == status.HTTP_200_OK
        data = response.data
        assert "items" in data
        assert len(data["items"]) >= 1
        item = data["items"][0]
        assert item["name"] == "Swahili Coconut Snapper"
        assert item["station"] == "kitchen"

    def test_admin_create_menu_item(
        self,
        dining_tenant: Tenant,
        dining_menu_category: MenuCategory,
        rf: object,
    ) -> None:
        """ADM-MNU-002 adds new dish to menu catalog."""
        from django.test import RequestFactory

        from identity.models import User
        from identity.services import create_session

        staff = User.objects.create_user(
            email="headchef2@talisman.com",
            password="KitchenPass123!",
            first_name="Chef",
            last_name="Otieno",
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

        payload = {
            "categoryId": str(dining_menu_category.id),
            "name": "Diani Crab Cakes",
            "slug": "diani-crab-cakes",
            "description": "Lump blue swimmer crab with avocado lime puree",
            "priceMinor": 185000,
            "currency": "KES",
            "station": "kitchen",
            "dietaryTags": ["pescatarian"],
            "allergens": ["crustacean"],
            "isAvailable": True,
        }
        response = client.post("/api/v1/admin/menu/items", data=payload)
        assert response.status_code == status.HTTP_201_CREATED
        data = response.data
        assert data["name"] == "Diani Crab Cakes"
        assert data["priceMinor"] == 185000
        assert "ETag" in response.headers

    def test_admin_update_menu_item_with_concurrency(
        self,
        dining_tenant: Tenant,
        dining_menu_item: MenuItem,
        dining_menu_category: MenuCategory,
        rf: object,
    ) -> None:
        """ADM-MNU-003 updates dish price and requires matching If-Match."""
        from django.test import RequestFactory

        from identity.models import User
        from identity.services import create_session

        staff = User.objects.create_user(
            email="headchef3@talisman.com",
            password="KitchenPass123!",
            first_name="Chef",
            last_name="Otieno",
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

        update_payload = {
            "categoryId": str(dining_menu_category.id),
            "name": "Swahili Coconut Snapper (Special)",
            "slug": "swahili-coconut-snapper",
            "description": "Updated specialty recipe",
            "priceMinor": 260000,  # Price adjustment
            "currency": "KES",
            "station": "kitchen",
        }

        # 1. Missing If-Match raises 428
        res_missing = client.put(
            f"/api/v1/admin/menu/items/{dining_menu_item.id}",
            data=update_payload,
        )
        assert res_missing.status_code == status.HTTP_428_PRECONDITION_REQUIRED

        # 2. Stale ETag raises 412
        res_stale = client.put(
            f"/api/v1/admin/menu/items/{dining_menu_item.id}",
            data=update_payload,
            HTTP_IF_MATCH='"999"',
        )
        assert res_stale.status_code == status.HTTP_412_PRECONDITION_FAILED

        # 3. Valid If-Match succeeds
        res_ok = client.put(
            f"/api/v1/admin/menu/items/{dining_menu_item.id}",
            data=update_payload,
            HTTP_IF_MATCH=f'"{dining_menu_item.version}"',
        )
        assert res_ok.status_code == status.HTTP_200_OK
        assert res_ok.data["priceMinor"] == 260000
        assert res_ok.headers["ETag"] == f'"{dining_menu_item.version + 1}"'
