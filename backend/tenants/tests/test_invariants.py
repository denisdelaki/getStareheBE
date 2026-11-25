"""Tests verifying tenant configuration invariants."""

import pytest
from django.core.exceptions import ValidationError

from tenants.capabilities import TenantCapability
from tenants.validators import validate_tenant_config_invariants


class TestTenantInvariants:
    def test_dining_only_valid_configuration(self) -> None:
        validate_tenant_config_invariants(
            business_type="dining_only",
            capabilities=[TenantCapability.DINING.value, TenantCapability.QR_TABLE_ORDERING.value],
            fulfillment={"dineIn": True, "takeaway": True, "delivery": False, "roomService": False},
        )

    def test_dining_only_cannot_have_lodging(self) -> None:
        with pytest.raises(ValidationError, match="cannot have 'lodging' capability"):
            validate_tenant_config_invariants(
                business_type="dining_only",
                capabilities=[TenantCapability.DINING.value, TenantCapability.LODGING.value],
                fulfillment={"dineIn": True},
            )

    def test_dining_only_cannot_have_room_service(self) -> None:
        with pytest.raises(ValidationError, match="cannot offer 'roomService'"):
            validate_tenant_config_invariants(
                business_type="dining_only",
                capabilities=[TenantCapability.DINING.value],
                fulfillment={"dineIn": True, "roomService": True},
            )

    def test_dining_only_requires_at_least_one_fulfillment(self) -> None:
        with pytest.raises(ValidationError, match="must offer at least one"):
            validate_tenant_config_invariants(
                business_type="dining_only",
                capabilities=[TenantCapability.DINING.value],
                fulfillment={"dineIn": False, "takeaway": False, "delivery": False},
            )

    def test_room_service_requires_lodging_and_dining(self) -> None:
        with pytest.raises(
            ValidationError, match="'roomService' fulfillment strictly requires both"
        ):
            validate_tenant_config_invariants(
                business_type="hotel",
                capabilities=[TenantCapability.LODGING.value],  # missing dining
                fulfillment={"roomService": True},
            )

    def test_qr_table_ordering_requires_dine_in(self) -> None:
        with pytest.raises(ValidationError, match="'qrTableOrdering' capability requires 'dineIn'"):
            validate_tenant_config_invariants(
                business_type="hotel",
                capabilities=[
                    TenantCapability.DINING.value,
                    TenantCapability.QR_TABLE_ORDERING.value,
                ],
                fulfillment={"dineIn": False, "takeaway": True},
            )
