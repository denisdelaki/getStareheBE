"""Platform capability management and tenant isolation tests."""

import pytest
from django.test import RequestFactory
from rest_framework import status

from core.audit.models import AuditEvent
from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from tenants.capabilities import TenantCapability
from tenants.models import Tenant, TenantConfig, TenantConfigHistory


@pytest.mark.django_db
def test_capability_updates_are_persistent_audited_and_tenant_scoped(
    hotel_tenant: Tenant,
    other_tenant: Tenant,
    platform_session: tuple[str, str],
    authenticated_admin_client: TenantClient,
) -> None:
    token, csrf = platform_session
    platform = TenantClient(
        host="platform.getstarehe.com", session_token=token, audience="platform", csrf_token=csrf
    )
    before = ["lodging", "dining", "loyalty"]
    url = f"/api/v1/platform/tenants/{hotel_tenant.id}/capabilities"
    initial = authenticated_admin_client.get("/api/v1/admin/services")
    assert initial.status_code == status.HTTP_403_FORBIDDEN
    assert initial.json()["error"]["code"] == "CAPABILITY_DISABLED"

    updated = before + ["experiences"]
    response = platform.patch(
        url,
        data={"capabilities": updated, "expectedCapabilities": before, "reason": "Add services"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["capabilities"] == updated
    config = TenantConfig.objects.get(tenant=hotel_tenant)
    assert config.config["capabilities"] == updated
    assert config.version == 2
    assert TenantConfigHistory.objects.filter(tenant=hotel_tenant, version=2).exists()
    audit = AuditEvent.objects.get(action="tenant.capabilities_changed", tenant_id=hotel_tenant.id)
    assert audit.changes["capabilities"] == [before, updated]
    assert audit.changes["reason"] == "Add services"
    assert TenantConfig.objects.get(tenant=other_tenant).config["capabilities"] == [
        "lodging",
        "dining",
    ]
    assert (
        authenticated_admin_client.get("/api/v1/admin/services").status_code == status.HTTP_200_OK
    )
    stale = platform.patch(
        url, data={"capabilities": before, "expectedCapabilities": before, "reason": "Stale edit"}
    )
    assert stale.status_code == status.HTTP_409_CONFLICT
    removed = platform.patch(
        url,
        data={"capabilities": before, "expectedCapabilities": updated, "reason": "Remove service"},
    )
    assert removed.status_code == status.HTTP_200_OK
    assert (
        authenticated_admin_client.get("/api/v1/admin/services").status_code
        == status.HTTP_403_FORBIDDEN
    )


@pytest.mark.django_db
def test_invalid_capability_changes_are_rejected(
    dining_tenant: Tenant, hotel_tenant: Tenant, platform_session: tuple[str, str]
) -> None:
    token, csrf = platform_session
    client = TenantClient(
        host="platform.getstarehe.com", session_token=token, audience="platform", csrf_token=csrf
    )
    before = ["dining", "tableReservations", "qrTableOrdering"]
    url = f"/api/v1/platform/tenants/{dining_tenant.id}/capabilities"
    for selected in ([*before, "lodging"], ["tableReservations"], [*before, "unknown"]):
        response = client.patch(
            url,
            data={
                "capabilities": selected,
                "expectedCapabilities": before,
                "reason": "Test change",
            },
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert TenantConfig.objects.get(tenant=dining_tenant).config["capabilities"] == before

    hotel_before = ["lodging", "dining", "loyalty"]
    response = client.patch(
        f"/api/v1/platform/tenants/{hotel_tenant.id}/capabilities",
        data={
            "capabilities": ["dining"],
            "expectedCapabilities": hotel_before,
            "reason": "No lodging",
        },
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_platform_owner_can_enable_all_capabilities(
    hotel_tenant: Tenant, platform_session: tuple[str, str]
) -> None:
    token, csrf = platform_session
    client = TenantClient(
        host="platform.getstarehe.com", session_token=token, audience="platform", csrf_token=csrf
    )
    response = client.patch(
        f"/api/v1/platform/tenants/{hotel_tenant.id}/capabilities",
        data={
            "capabilities": TenantCapability.values(),
            "expectedCapabilities": ["lodging", "dining", "loyalty"],
            "reason": "Enable all modules",
        },
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["capabilities"] == TenantCapability.values()


@pytest.mark.django_db
def test_tenant_admin_cannot_change_platform_capabilities(
    hotel_tenant: Tenant, authenticated_admin_client: TenantClient
) -> None:
    response = authenticated_admin_client.patch(
        f"/api/v1/platform/tenants/{hotel_tenant.id}/capabilities",
        data={"capabilities": [], "expectedCapabilities": [], "reason": "Unauthorized"},
    )
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


@pytest.mark.django_db
def test_platform_support_cannot_change_capabilities(hotel_tenant: Tenant) -> None:
    support = User.objects.create_user(
        email="capability-support@example.com",
        audience="platform",
        role="platform_support",
        is_staff=True,
    )
    _, token, csrf = create_session(support, audience="platform", request=RequestFactory().get("/"))
    client = TenantClient(
        host="platform.getstarehe.com", session_token=token, audience="platform", csrf_token=csrf
    )
    response = client.patch(
        f"/api/v1/platform/tenants/{hotel_tenant.id}/capabilities",
        data={
            "capabilities": ["lodging", "dining", "loyalty", "experiences"],
            "expectedCapabilities": ["lodging", "dining", "loyalty"],
            "reason": "Not authorized",
        },
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "experiences" not in TenantConfig.objects.get(tenant=hotel_tenant).config["capabilities"]
