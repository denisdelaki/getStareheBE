"""Validation rules and architectural invariants for tenant configurations and capabilities."""

from typing import Any

from django.core.exceptions import ValidationError

from tenants.capabilities import TenantCapability


def validate_tenant_config_invariants(
    business_type: str,
    capabilities: list[str],
    fulfillment: dict[str, bool],
) -> None:
    """
    Enforces strict business invariants for tenant configurations:
    1. Dining-only property:
       - 'dining' capability MUST be enabled.
       - 'lodging' capability MUST be disabled.
       - 'roomService' fulfillment MUST be disabled.
       - At least one of [dineIn, takeaway, delivery] fulfillment MUST be enabled.
    2. Room Service fulfillment:
       - Strictly requires both 'lodging' AND 'dining' capabilities.
    3. QR Table Ordering & Table Reservations:
       - Strictly require 'dineIn' fulfillment.
    4. Capability identifiers:
       - Must belong to the canonical TenantCapability enum.
    """
    valid_caps = set(TenantCapability.values())
    unknown_caps = set(capabilities) - valid_caps
    if unknown_caps:
        raise ValidationError(
            f"Unknown capability identifiers: {sorted(unknown_caps)}. "
            f"Allowed capabilities are: {sorted(valid_caps)}"
        )

    caps_set = set(capabilities)
    dine_in = fulfillment.get("dineIn", False)
    takeaway = fulfillment.get("takeaway", False)
    delivery = fulfillment.get("delivery", False)
    room_service = fulfillment.get("roomService", False)

    # Invariant 1: Dining-only venue rules
    if business_type == "dining_only":
        if TenantCapability.LODGING.value in caps_set:
            raise ValidationError("Dining-only venues cannot have 'lodging' capability enabled.")
        if TenantCapability.DINING.value not in caps_set:
            raise ValidationError("Dining-only venues MUST have 'dining' capability enabled.")
        if room_service:
            raise ValidationError("Dining-only venues cannot offer 'roomService' fulfillment.")
        if not (dine_in or takeaway or delivery):
            raise ValidationError(
                "Dining-only venues must offer at least one of [dineIn, takeaway, delivery]."
            )

    # Invariant 2: Room Service requirements
    if room_service:
        if (
            TenantCapability.LODGING.value not in caps_set
            or TenantCapability.DINING.value not in caps_set
        ):
            raise ValidationError(
                "'roomService' fulfillment strictly requires both 'lodging' "
                "and 'dining' capabilities."
            )

    # Invariant 3: QR table ordering and reservations require dineIn
    if TenantCapability.QR_TABLE_ORDERING.value in caps_set and not dine_in:
        raise ValidationError(
            "'qrTableOrdering' capability requires 'dineIn' fulfillment to be enabled."
        )

    if TenantCapability.TABLE_RESERVATIONS.value in caps_set and not dine_in:
        raise ValidationError(
            "'tableReservations' capability requires 'dineIn' fulfillment to be enabled."
        )


def validate_tenant_config_payload(business_type: str, config: dict[str, Any]) -> None:
    """Validates the complete JSON config payload of a tenant."""
    capabilities = config.get("capabilities", [])
    fulfillment = config.get("fulfillment", {})
    validate_tenant_config_invariants(business_type, capabilities, fulfillment)
