"""Tests for Curated Experiences & Services (PUB-EXP-001, PUB-EXP-002, ADM-SRV-001..003)."""

import base64
from typing import cast

import pytest
from django.test import RequestFactory, override_settings
from rest_framework import status

from api.v1.admin.serializers import AdminServiceCreateSerializer
from catalog.models import Experience
from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from tenants.models import Domain, Tenant, TenantConfig


@pytest.fixture
def experiences_tenant(db: object) -> Tenant:
    t = Tenant.objects.create(
        name="Starehe Coastal Retreat",
        slug="starehe-retreat",
        business_type="hotel",
        status="active",
    )
    Domain.objects.create(
        tenant=t,
        host="retreat.getstarehe.com",
        kind="platform_subdomain",
        is_verified=True,
        is_primary=True,
    )
    TenantConfig.objects.create(
        tenant=t,
        config={
            "capabilities": ["lodging", "dining", "experiences"],
            "fulfillment": {
                "dineIn": True,
                "roomService": True,
                "takeaway": False,
                "delivery": False,
            },
        },
    )
    return t


@pytest.fixture
def exp_public_client() -> TenantClient:
    return TenantClient(host="retreat.getstarehe.com", audience="public")


@pytest.fixture
def exp_staff_user(experiences_tenant: Tenant) -> User:
    return User.objects.create_user(
        email="concierge@starehe.com",
        password="ConciergePass123!",
        first_name="Zahara",
        last_name="Ali",
        audience="admin",
        role="manager",
        tenant=experiences_tenant,
        is_staff=True,
    )


@pytest.fixture
def exp_staff_client(exp_staff_user: User, rf: RequestFactory) -> TenantClient:
    req = rf.get("/")
    _, raw_token, csrf_token = create_session(exp_staff_user, audience="admin", request=req)
    return TenantClient(
        host="retreat.getstarehe.com",
        session_token=raw_token,
        audience="admin",
        csrf_token=csrf_token,
    )


@pytest.fixture
def sample_experience(experiences_tenant: Tenant) -> Experience:
    return cast(
        Experience,
        Experience.unscoped.create(
            tenant_id=experiences_tenant.id,
            name="Sunset Dhow Sailing",
            slug="sunset-dhow-sailing",
            category="Experiences",
            tag="OCEAN",
            headline="Chase the golden coastal horizon",
            description="Board a handcrafted Swahili wooden dhow into the reef.",
            full_description="Step aboard a traditional Swahili sailing dhow at Diani shores.",
            duration="2 hours",
            base_price_minor=800000,
            currency="KES",
            price_display="KES 8,000 / person",
            image_url="/assets/images/home/experience-ocean.jpg",
            image_alt="Wooden dhow sailing peacefully into the golden ocean sunset",
            inclusions=["Private boat and skipper", "Swahili canapés", "Chilled refreshments"],
            schedule="Daily from 16:30 to 18:30",
            location="Diani Beach lagoon departure",
            status="published",
            is_published=True,
            sort_order=1,
        ),
    )


@pytest.fixture
def draft_experience(experiences_tenant: Tenant) -> Experience:
    return cast(
        Experience,
        Experience.unscoped.create(
            tenant_id=experiences_tenant.id,
            name="Secret Coral Garden Tour",
            slug="secret-coral-garden-tour",
            category="Experiences",
            tag="SNORKEL",
            headline="Exclusive marine excursion",
            description="Private guided tour to hidden reef.",
            duration="3 hours",
            base_price_minor=1200000,
            currency="KES",
            price_display="KES 12,000 / person",
            status="draft",
            is_published=False,
            sort_order=2,
        ),
    )


@pytest.mark.django_db
class TestCuratedExperiences:
    def test_capability_gating_rejects_tenant_without_experiences(
        self,
        hotel_tenant: Tenant,
    ) -> None:
        """Tenants without 'experiences' capability get 403 CAPABILITY_DISABLED."""
        client = TenantClient(host="hotela.getstarehe.com", audience="public")
        res = client.get("/api/v1/public/experiences")
        assert res.status_code == status.HTTP_403_FORBIDDEN
        data = res.json()
        assert data["error"]["code"] == "CAPABILITY_DISABLED"

    def test_public_list_published_experiences_with_category_filter(
        self,
        exp_public_client: TenantClient,
        sample_experience: Experience,
        draft_experience: Experience,
    ) -> None:
        """PUB-EXP-001: Lists only published experiences, supports category filtering."""
        res = exp_public_client.get("/api/v1/public/experiences")
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert len(data) == 1
        assert data[0]["slug"] == sample_experience.slug
        assert data[0]["priceKes"] == 8000
        assert data[0]["priceDisplay"] == "KES 8,000 / person"
        assert res.headers.get("ETag") is not None
        assert "public, max-age=300" in res.headers.get("Cache-Control", "")

        # Category filter matches
        res_cat = exp_public_client.get("/api/v1/public/experiences?category=Experiences")
        assert res_cat.status_code == status.HTTP_200_OK
        assert len(res_cat.json()) == 1

        # Non-matching category returns empty list
        res_empty = exp_public_client.get("/api/v1/public/experiences?category=Spa")
        assert res_empty.status_code == status.HTTP_200_OK
        assert len(res_empty.json()) == 0

    def test_public_experience_detail_and_draft_hidden(
        self,
        exp_public_client: TenantClient,
        sample_experience: Experience,
        draft_experience: Experience,
    ) -> None:
        """PUB-EXP-002: Details returned for published items; draft items return 404."""
        # Published detail
        res = exp_public_client.get(f"/api/v1/public/experiences/{sample_experience.slug}")
        assert res.status_code == status.HTTP_200_OK
        assert res.json()["title"] == sample_experience.name
        assert res.headers.get("ETag") == sample_experience.get_etag()

        # Draft item is not found publicly
        res_draft = exp_public_client.get(f"/api/v1/public/experiences/{draft_experience.slug}")
        assert res_draft.status_code == status.HTTP_404_NOT_FOUND

        # Non-existent slug returns 404
        res_404 = exp_public_client.get("/api/v1/public/experiences/non-existent-activity")
        assert res_404.status_code == status.HTTP_404_NOT_FOUND

    def test_admin_list_services_includes_draft_and_published(
        self,
        exp_staff_client: TenantClient,
        sample_experience: Experience,
        draft_experience: Experience,
    ) -> None:
        """ADM-SRV-001: Staff view lists both draft and published services."""
        res = exp_staff_client.get("/api/v1/admin/services")
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert len(data) == 2
        slugs = [item["slug"] for item in data]
        assert "sunset-dhow-sailing" in slugs
        assert "secret-coral-garden-tour" in slugs
        assert res.headers.get("ETag") is not None

    def test_admin_create_service(
        self,
        exp_staff_client: TenantClient,
        experiences_tenant: Tenant,
    ) -> None:
        """ADM-SRV-002: Staff can create a new service offering."""
        payload = {
            "name": "The Starehe Ocean Spa",
            "slug": "the-starehe-ocean-spa",
            "category": "Spa",
            "tag": "WELLNESS",
            "headline": "Holistic rejuvenation with sea botanicals",
            "description": "Open-air treatment pavilions with restorative sound therapies.",
            "duration": "90 mins",
            "priceKes": 12000,
            "priceDisplay": "KES 12,000 / treatment",
            "inclusions": [
                "Foot-soak welcome ritual",
                "Full body deep tissue massage",
            ],
            "schedule": "Daily from 09:00 to 19:00",
            "location": "Garden Spa Sanctuary",
            "status": "draft",
        }
        res = exp_staff_client.post("/api/v1/admin/services", data=payload)
        assert res.status_code == status.HTTP_201_CREATED
        data = res.json()
        assert data["name"] == "The Starehe Ocean Spa"
        assert data["slug"] == "the-starehe-ocean-spa"
        assert data["priceKes"] == 12000
        assert data["basePriceMinor"] == 1200000
        assert data["status"] == "draft"
        assert data["isPublished"] is False
        assert res.headers.get("ETag") is not None

        # Verify in DB
        created = Experience.unscoped.get(
            tenant_id=experiences_tenant.id,
            slug="the-starehe-ocean-spa",
        )
        assert created.base_price_minor == 1200000

    def test_service_images_are_stored_and_accessible_only_to_tenant_staff(
        self,
        exp_staff_client: TenantClient,
        exp_public_client: TenantClient,
        experiences_tenant: Tenant,
        other_tenant: Tenant,
    ) -> None:
        image = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nimage").decode()
        result = exp_staff_client.post(
            "/api/v1/admin/services",
            data={"name": "Spa", "slug": "spa-images", "images": [image, image]},
        )
        assert result.status_code == status.HTTP_201_CREATED
        service_id = result.json()["id"]
        service = Experience.unscoped.get(id=service_id, tenant_id=experiences_tenant.id)
        assert service.images == [image, image]
        assert "images" not in result.json()
        assert "images" not in exp_staff_client.get("/api/v1/admin/services").json()[0]

        retrieved = exp_staff_client.get(f"/api/v1/admin/services/{service_id}/images")
        assert retrieved.status_code == status.HTTP_200_OK
        assert retrieved.json() == {"images": [image, image]}
        assert retrieved["Cache-Control"] == "private, no-store"
        assert (
            exp_public_client.get(f"/api/v1/admin/services/{service_id}/images").status_code == 401
        )

        foreign_service = Experience.unscoped.create(
            tenant_id=other_tenant.id, name="Foreign", slug="foreign", images=[image]
        )
        foreign = exp_staff_client.get(f"/api/v1/admin/services/{foreign_service.id}/images")
        assert foreign.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.parametrize(
        "images",
        [
            ["data:image/svg+xml;base64,PHN2Zz4="],
            ["data:image/png;base64,%%%"],
            ["data:image/jpeg;base64," + base64.b64encode(b"not a jpeg").decode()],
            ["data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()] * 6,
        ],
    )
    def test_invalid_images_rejected(self, images: list[str]) -> None:
        serializer = AdminServiceCreateSerializer(
            data={"name": "Spa", "slug": "spa", "images": images}
        )
        assert not serializer.is_valid()
        assert "images" in serializer.errors

    def test_image_size_limit(self) -> None:
        prefix = b"\x89PNG\r\n\x1a\n"
        for size, valid in ((10 * 1024 * 1024, True), (10 * 1024 * 1024 + 1, False)):
            image = "data:image/png;base64," + base64.b64encode(
                prefix + b"\x00" * (size - len(prefix))
            ).decode()
            serializer = AdminServiceCreateSerializer(
                data={"name": "Spa", "slug": "spa", "images": [image]}
            )
            assert serializer.is_valid() is valid

    def test_ten_mib_image_can_be_uploaded(self, exp_staff_client: TenantClient) -> None:
        prefix = b"\x89PNG\r\n\x1a\n"
        image = "data:image/png;base64," + base64.b64encode(
            prefix + b"\x00" * (10 * 1024 * 1024 - len(prefix))
        ).decode()
        response = exp_staff_client.post(
            "/api/v1/admin/services",
            data={"name": "Spa", "slug": "spa-large", "images": [image]},
        )
        assert response.status_code == status.HTTP_201_CREATED
        fetched = exp_staff_client.get(f"/api/v1/admin/services/{response.json()['id']}/images")
        assert fetched.status_code == status.HTTP_200_OK
        assert fetched.json()["images"] == [image]

    @override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=1024)
    def test_service_request_body_is_bounded(self, exp_staff_client: TenantClient) -> None:
        image = "data:image/png;base64," + base64.b64encode(
            b"\x89PNG\r\n\x1a\n" + b"x" * 2048
        ).decode()
        response = exp_staff_client.post(
            "/api/v1/admin/services",
            data={"name": "Spa", "slug": "spa-too-large", "images": [image]},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert not Experience.unscoped.filter(slug="spa-too-large").exists()

    def test_admin_publish_service_with_optimistic_concurrency(
        self,
        exp_staff_client: TenantClient,
        draft_experience: Experience,
    ) -> None:
        """ADM-SRV-003: Staff can toggle published status with mandatory If-Match concurrency."""
        # 1. Missing If-Match -> 428 PRECONDITION_REQUIRED
        res_no_etag = exp_staff_client.post(
            f"/api/v1/admin/services/{draft_experience.id}/publish",
            data={"publish": True},
        )
        assert res_no_etag.status_code == status.HTTP_428_PRECONDITION_REQUIRED

        # 2. Stale ETag -> 412 PRECONDITION_FAILED
        res_stale = exp_staff_client.post(
            f"/api/v1/admin/services/{draft_experience.id}/publish",
            data={"publish": True},
            headers={"If-Match": '"stale-etag-value"'},
        )
        assert res_stale.status_code == status.HTTP_412_PRECONDITION_FAILED

        # 3. Valid ETag -> 200 OK and status transitions to published
        etag = draft_experience.get_etag()
        res_ok = exp_staff_client.post(
            f"/api/v1/admin/services/{draft_experience.id}/publish",
            data={"publish": True},
            headers={"If-Match": etag},
        )
        assert res_ok.status_code == status.HTTP_200_OK
        data = res_ok.json()
        assert data["status"] == "published"
        assert data["isPublished"] is True
        assert res_ok.headers.get("ETag") != etag

        draft_experience.refresh_from_db()
        assert draft_experience.status == "published"
        assert draft_experience.is_published is True

    def test_cross_tenant_service_isolation(
        self,
        exp_staff_client: TenantClient,
        other_tenant: Tenant,
    ) -> None:
        """Staff from tenant A cannot read or mutate services of tenant B."""
        foreign_service = cast(
            Experience,
            Experience.unscoped.create(
                tenant_id=other_tenant.id,
                name="Stanley Heritage Walking Tour",
                slug="stanley-heritage-walk",
                category="Experiences",
                status="draft",
                is_published=False,
            ),
        )

        # Attempt to publish foreign service returns 404 (not found in tenant scope)
        res = exp_staff_client.post(
            f"/api/v1/admin/services/{foreign_service.id}/publish",
            data={"publish": True},
            headers={"If-Match": foreign_service.get_etag()},
        )
        assert res.status_code == status.HTTP_404_NOT_FOUND
