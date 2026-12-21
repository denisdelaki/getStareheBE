"""Tests for Curated Experiences & Services (PUB-EXP-001, PUB-EXP-002, ADM-SRV-001..003)."""

import base64
from datetime import timedelta
from typing import cast

import pytest
from django.test import RequestFactory, override_settings
from django.utils import timezone
from rest_framework import status

from api.v1.admin.serializers import AdminServiceCreateSerializer
from catalog.models import Experience, ExperienceBooking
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


def member_client(tenant: Tenant, email: str) -> TenantClient:
    user = User.objects.create_user(email=email, tenant=tenant, first_name="Guest")
    _, token, csrf = create_session(user, audience="member", request=RequestFactory().get("/"))
    return TenantClient(
        host="retreat.getstarehe.com", session_token=token, audience="member", csrf_token=csrf
    )


MEMBER_VISITS = "/api/v1/member/experience-bookings"
ADMIN_VISITS = "/api/v1/admin/experience-bookings"
PUBLIC_SERVICES = "/api/v1/public/experiences"


@pytest.mark.django_db
class TestCuratedExperiences:
    def test_ordered_gallery(
        self, sample_experience: Experience, exp_public_client: TenantClient, other_tenant: Tenant
    ) -> None:
        service = sample_experience
        detail = f"{PUBLIC_SERVICES}/{service.slug}"
        assert exp_public_client.get(detail).json()["images"] == [service.image_url]
        service.image_url = ""
        service.image_alt = ""
        service.save()
        assert exp_public_client.get(detail).json()["images"] == []
        png = b"\x89PNG\r\n\x1a\nimage"
        jpeg = b"\xff\xd8\xffphoto"
        service.images = [
            "data:image/png;base64," + base64.b64encode(png).decode(),
            "data:image/jpeg;base64," + base64.b64encode(jpeg).decode(),
        ]
        service.save()
        urls = [
            f"{PUBLIC_SERVICES}/{service.id}/images/{i}?tenantId={service.tenant_id}"
            for i in range(2)
        ]
        result = exp_public_client.get(detail).json()
        assert result["images"] == urls
        assert result["imageUrl"] == urls[0]
        assert result["imageAlt"] == service.name
        assert exp_public_client.get(PUBLIC_SERVICES).json()[0]["images"] == urls
        for url, raw, mime in zip(urls, [png, jpeg], ["image/png", "image/jpeg"], strict=True):
            photo = exp_public_client.get(url)
            assert photo.status_code == 200
            assert photo.content == raw
            assert photo["Content-Type"] == mime
            assert "no-store" in photo["Cache-Control"]
        assert exp_public_client.get(f"{PUBLIC_SERVICES}/{service.id}/images/2").status_code == 404
        foreign = Experience.unscoped.create(
            tenant_id=other_tenant.id,
            name="Foreign",
            slug="foreign",
            images=service.images,
            status="published",
            is_published=True,
        )
        for suffix in ("images/0", "reviews"):
            path = f"{PUBLIC_SERVICES}/{foreign.id}/{suffix}"
            assert exp_public_client.get(path).status_code == 404
        service.status = "draft"
        service.save()
        assert exp_public_client.get(urls[0]).status_code == 404

    def test_verified_review_lifecycle(
        self,
        experiences_tenant: Tenant,
        sample_experience: Experience,
        draft_experience: Experience,
        exp_staff_client: TenantClient,
        exp_public_client: TenantClient,
    ) -> None:
        owner = member_client(experiences_tenant, "owner@example.com")
        other = member_client(experiences_tenant, "other@example.com")
        later = (timezone.now() + timedelta(days=1)).isoformat()
        past = timezone.now() - timedelta(days=1)
        payload = {"experienceId": str(sample_experience.id), "startsAt": later}
        draft = {**payload, "experienceId": str(draft_experience.id)}
        assert owner.post(MEMBER_VISITS, draft).status_code == 404
        assert (
            owner.post(MEMBER_VISITS, {**payload, "startsAt": past.isoformat()}).status_code == 400
        )
        response = owner.post(MEMBER_VISITS, {**payload, "status": "completed", "rating": 5})
        assert response.status_code == 201
        visit = response.json()
        assert visit["status"] == "requested" and not visit["canReview"]
        assert owner.post(MEMBER_VISITS, payload).status_code == 409
        assert other.get(MEMBER_VISITS).json()["items"] == []
        assert exp_staff_client.get(ADMIN_VISITS).json()["items"][0]["memberName"] == "Guest"
        change = f"{ADMIN_VISITS}/{visit['id']}/status"
        review = f"{MEMBER_VISITS}/{visit['id']}/review"
        public = f"{PUBLIC_SERVICES}/{sample_experience.id}/reviews"
        content = {"rating": 4, "comment": "  Lovely afternoon.  "}
        assert owner.put(review, content).status_code == 422
        assert exp_staff_client.patch(change, {"status": "completed"}).status_code == 422
        assert exp_staff_client.patch(change, {"status": "confirmed"}).status_code == 200
        assert exp_staff_client.patch(change, {"status": "completed"}).status_code == 422
        assert owner.put(review, content).status_code == 422
        assert exp_public_client.get(public).json()["count"] == 0
        ExperienceBooking.unscoped.filter(pk=visit["id"]).update(starts_at=past)
        assert exp_staff_client.patch(change, {"status": "completed"}).status_code == 200
        assert exp_staff_client.get(ADMIN_VISITS).json()["items"] == []
        assert owner.get(MEMBER_VISITS).json()["items"][0]["canReview"]
        assert other.put(review, content).status_code == 404
        invalid_changes: list[dict[str, object]] = [
            {"rating": 0},
            {"rating": 6},
            {"comment": " "},
            {"comment": "x" * 1501},
        ]
        for changes in invalid_changes:
            assert owner.put(review, {**content, **changes}).status_code == 400
        assert owner.put(review, content).status_code == 200
        page = exp_public_client.get(public).json()
        assert page["count"] == 1 and page["average"] == 4
        assert set(page["items"][0]) == {"rating", "comment", "reviewedAt"}
        assert page["items"][0]["comment"] == "Lovely afternoon."
        assert owner.put(review, {**content, "rating": 5}).status_code == 200
        page = exp_public_client.get(public).json()
        assert page["count"] == 1 and page["average"] == 5
        sample_experience.is_published = False
        sample_experience.save()
        assert exp_public_client.get(public).status_code == 404
        assert owner.put(review, content).status_code == 404

    def test_review_pages_and_other_tenant_visits(
        self,
        experiences_tenant: Tenant,
        sample_experience: Experience,
        exp_public_client: TenantClient,
        exp_staff_client: TenantClient,
        other_tenant: Tenant,
    ) -> None:
        now = timezone.now()
        guest = User.objects.create_user(email="visitor@example.com", tenant=experiences_tenant)
        for score in (3, 5):
            ExperienceBooking.unscoped.create(
                tenant_id=experiences_tenant.id,
                experience=sample_experience,
                member=guest,
                starts_at=now - timedelta(days=score),
                status="completed",
                completed_at=now - timedelta(days=score, hours=-1),
                rating=score,
                comment=f"Rating {score}",
                reviewed_at=now - timedelta(hours=score),
            )
        path = f"{PUBLIC_SERVICES}/{sample_experience.id}/reviews"
        first = exp_public_client.get(path, {"limit": 1}).json()
        assert first["count"] == 2 and first["average"] == 4
        assert first["items"][0]["rating"] == 3 and first["hasMore"]
        second = exp_public_client.get(path, {"limit": 1, "cursor": first["nextCursor"]}).json()
        assert second["items"][0]["rating"] == 5 and not second["hasMore"]
        assert second["count"] == 2 and second["average"] == 4

        foreign = Experience.unscoped.create(
            tenant_id=other_tenant.id,
            name="Foreign",
            slug="elsewhere",
            status="published",
            is_published=True,
        )
        visitor = User.objects.create_user(email="visitor@example.com", tenant=other_tenant)
        booking = ExperienceBooking.unscoped.create(
            tenant_id=other_tenant.id, experience=foreign, member=visitor, starts_at=now
        )
        owner = member_client(experiences_tenant, "member@example.com")
        request = {
            "experienceId": str(foreign.id),
            "startsAt": (now + timedelta(hours=1)).isoformat(),
        }
        assert owner.post(MEMBER_VISITS, request).status_code == 404
        assert exp_staff_client.get(ADMIN_VISITS).json()["items"] == []
        change = f"{ADMIN_VISITS}/{booking.id}/status"
        assert exp_staff_client.patch(change, {"status": "confirmed"}).status_code == 404

    def test_staff_permissions_and_cancellation(
        self,
        experiences_tenant: Tenant,
        sample_experience: Experience,
        exp_staff_user: User,
        exp_staff_client: TenantClient,
    ) -> None:
        owner = member_client(experiences_tenant, "guest@example.com")
        payload = {
            "experienceId": str(sample_experience.id),
            "startsAt": (timezone.now() + timedelta(days=1)).isoformat(),
        }
        visit = owner.post(MEMBER_VISITS, payload).json()
        change = f"{ADMIN_VISITS}/{visit['id']}/status"
        exp_staff_user.role = "staff"
        exp_staff_user.save()
        assert exp_staff_client.patch(change, {"status": "confirmed"}).status_code == 403
        exp_staff_user.role = "manager"
        exp_staff_user.save()
        assert exp_staff_client.patch(change, {"status": "cancelled"}).status_code == 200
        assert exp_staff_client.patch(change, {"status": "completed"}).status_code == 422
        review = f"{MEMBER_VISITS}/{visit['id']}/review"
        assert owner.put(review, {"rating": 5, "comment": "Great"}).status_code == 422
        assert owner.post(MEMBER_VISITS, payload).status_code == 201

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
        assert "no-cache" in res.headers.get("Cache-Control", "")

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
            image = (
                "data:image/png;base64,"
                + base64.b64encode(prefix + b"\x00" * (size - len(prefix))).decode()
            )
            serializer = AdminServiceCreateSerializer(
                data={"name": "Spa", "slug": "spa", "images": [image]}
            )
            assert serializer.is_valid() is valid

    def test_ten_mib_image_can_be_uploaded(self, exp_staff_client: TenantClient) -> None:
        prefix = b"\x89PNG\r\n\x1a\n"
        image = (
            "data:image/png;base64,"
            + base64.b64encode(prefix + b"\x00" * (10 * 1024 * 1024 - len(prefix))).decode()
        )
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
        image = (
            "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"x" * 2048).decode()
        )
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
