"""Tests verifying ORM-level tenant scoping and model immutability."""

import uuid

import pytest
from django.db import models

from core.tenancy.context import clear_context, set_active_tenant_id
from core.tenancy.models import TenantOwnedModel


class ConcreteTenantModel(TenantOwnedModel):
    """Test model inheriting from TenantOwnedModel."""

    title = models.CharField(max_length=100)

    class Meta:
        app_label = "tenants"


@pytest.mark.django_db
class TestTenantScopedModelAndManager:
    def teardown_method(self) -> None:
        clear_context()

    def test_save_without_tenant_context_raises_error(self) -> None:
        clear_context()
        instance = ConcreteTenantModel(title="Orphan Record")
        with pytest.raises(ValueError, match="active tenant context is required"):
            instance.save()

    def test_save_binds_active_tenant_context(self) -> None:
        tenant_a = uuid.uuid4()
        set_active_tenant_id(str(tenant_a))

        instance = ConcreteTenantModel.objects.create(title="Tenant A Room")
        assert instance.tenant_id == tenant_a

    def test_tenant_id_is_immutable_on_update(self) -> None:
        tenant_a = uuid.uuid4()
        tenant_b = uuid.uuid4()
        set_active_tenant_id(str(tenant_a))

        instance = ConcreteTenantModel.objects.create(title="Original Title")
        assert instance.tenant_id == tenant_a

        # Attempt to change tenant_id
        instance.tenant_id = tenant_b
        with pytest.raises(ValueError, match="tenant_id is immutable"):
            instance.save()

    def test_default_manager_scopes_to_active_tenant_only(self) -> None:
        tenant_a = uuid.uuid4()
        tenant_b = uuid.uuid4()

        # Create records under Tenant A
        set_active_tenant_id(str(tenant_a))
        item_a = ConcreteTenantModel.objects.create(title="Item A")

        # Create records under Tenant B
        set_active_tenant_id(str(tenant_b))
        item_b = ConcreteTenantModel.objects.create(title="Item B")

        # Query while in Tenant A context
        set_active_tenant_id(str(tenant_a))
        items_in_a = list(ConcreteTenantModel.objects.all())
        assert item_a in items_in_a
        assert item_b not in items_in_a

        # Query while in Tenant B context
        set_active_tenant_id(str(tenant_b))
        items_in_b = list(ConcreteTenantModel.objects.all())
        assert item_b in items_in_b
        assert item_a not in items_in_b

        # Query with no context returns zero records (default deny)
        clear_context()
        assert ConcreteTenantModel.objects.count() == 0

    def test_unscoped_manager_returns_all_records(self) -> None:
        tenant_a = uuid.uuid4()
        tenant_b = uuid.uuid4()

        set_active_tenant_id(str(tenant_a))
        ConcreteTenantModel.objects.create(title="Item A")

        set_active_tenant_id(str(tenant_b))
        ConcreteTenantModel.objects.create(title="Item B")

        clear_context()
        assert ConcreteTenantModel.all_tenants.count() == 2
