"""Dining mutation services (business logic and transactions)."""

import secrets
from typing import Any, cast
from uuid import UUID

from django.db import transaction
from django.utils.text import slugify

from core.audit.services import record_audit_event
from core.errors.catalog import (
    InvalidStateTransitionError,
    NotFoundError,
    ValidationError,
)
from core.outbox.services import enqueue_outbox_message
from dining.models import (
    DiningOrder,
    DiningOrderItem,
    DiningTable,
    MenuCategory,
    MenuItem,
    TableReservation,
)

# Valid state transitions matrix per fulfillment path (Known Problem 4)
FULFILLMENT_TRANSITIONS: dict[str, dict[str, list[str]]] = {
    "dine_in": {
        "received": ["preparing", "cancelled"],
        "preparing": ["ready", "cancelled"],
        "ready": ["served", "cancelled"],
        "served": ["completed"],
        "completed": [],
        "cancelled": [],
    },
    "takeaway": {
        "received": ["preparing", "cancelled"],
        "preparing": ["ready_for_pickup", "cancelled"],
        "ready_for_pickup": ["collected", "cancelled"],
        "collected": ["completed"],
        "completed": [],
        "cancelled": [],
    },
    "delivery": {
        "received": ["preparing", "cancelled"],
        "preparing": ["dispatched", "cancelled"],
        "dispatched": ["delivered", "cancelled"],
        "delivered": ["completed"],
        "completed": [],
        "cancelled": [],
    },
    "room_service": {
        "received": ["preparing", "cancelled"],
        "preparing": ["on_the_way", "cancelled"],
        "on_the_way": ["delivered", "cancelled"],
        "delivered": ["completed"],
        "completed": [],
        "cancelled": [],
    },
}


def create_dining_table(
    tenant_id: UUID | str,
    data: dict[str, Any],
) -> DiningTable:
    """Provisions a physical dining table and issues a cryptographically secure QR token."""
    qr_token = secrets.token_urlsafe(32)
    return cast(
        DiningTable,
        DiningTable.objects.create(
            tenant_id=tenant_id,
            table_number=data["table_number"],
            capacity=data.get("capacity", 4),
            station=data.get("station", "main_dining"),
            qr_token=qr_token,
            is_active=data.get("is_active", True),
        ),
    )


def create_dining_order(
    tenant_id: UUID | str,
    data: dict[str, Any],
) -> DiningOrder:
    """
    PUB-DIN-002: Atomically submits a dining order with item lines and calculates totals.
    - Generates unguessable 128-bit tracking token (PUB-DIN-003).
    - Generates sequential receipt number.
    - Validates menu items belong to the tenant.
    """
    items_data = data.get("items", [])
    if not items_data:
        raise ValidationError("Order must contain at least one item line.")

    tracking_token = secrets.token_urlsafe(32)
    order_count = DiningOrder.objects.filter(tenant_id=tenant_id).count() + 1
    sequential_id = f"ORD-{order_count:04d}"

    with transaction.atomic():
        order = cast(
            DiningOrder,
            DiningOrder.objects.create(
                tenant_id=tenant_id,
                sequential_id=sequential_id,
                tracking_token=tracking_token,
                fulfillment=data.get("fulfillment", "dine_in"),
                status="received",
                table_id=data.get("table_id"),
                room_number=data.get("room_number", ""),
                customer_name=data.get("customer_name", ""),
                customer_phone=data.get("customer_phone", ""),
                special_instructions=data.get("special_instructions", ""),
                currency=data.get("currency", "KES"),
            ),
        )

        subtotal_minor = 0
        for item_input in items_data:
            item_id = item_input.get("menu_item_id")
            menu_item = (
                MenuItem.objects.filter(
                    tenant_id=tenant_id,
                    id=item_id,
                ).first()
                if item_id
                else None
            )
            if not menu_item:
                raise ValidationError(f"Menu item '{item_id}' not found.")
            if not menu_item.is_available:
                raise ValidationError(f"Menu item '{menu_item.name}' is currently unavailable.")

            quantity = int(item_input.get("quantity", 1))
            unit_price = menu_item.price_minor
            item_name = menu_item.name
            station = menu_item.station
            line_total = unit_price * quantity
            subtotal_minor += line_total

            DiningOrderItem.objects.create(
                tenant_id=tenant_id,
                order=order,
                menu_item=menu_item,
                item_name=item_name,
                quantity=quantity,
                unit_price_minor=unit_price,
                total_price_minor=line_total,
                station=station,
                special_notes=item_input.get("special_notes", ""),
                modifiers=item_input.get("modifiers", []),
            )

        # Apply statutory Kenya tax (16% VAT + 2% Catering Levy = 18% standard)
        tax_minor = int(round(subtotal_minor * 0.18))
        total_minor = subtotal_minor + tax_minor

        order.subtotal_minor = subtotal_minor
        order.tax_minor = tax_minor
        order.total_minor = total_minor
        order.save(update_fields=["subtotal_minor", "tax_minor", "total_minor"])

        record_audit_event(
            tenant_id=str(tenant_id),
            action="dining.order.placed",
            user_id=None,
            resource_type="DiningOrder",
            resource_id=str(order.id),
            changes={
                "sequential_id": order.sequential_id,
                "fulfillment": order.fulfillment,
                "total_minor": order.total_minor,
            },
        )
        return order


def update_kitchen_order_status(
    order: DiningOrder,
    new_status: str,
    actor_id: str | None = None,
) -> DiningOrder:
    """
    ADM-KIT-002: Transitions order status according to fulfillment lifecycle matrix.
    Rejects invalid state transitions with 422 INVALID_STATE_TRANSITION.
    """
    fulfillment = order.fulfillment
    allowed_map = FULFILLMENT_TRANSITIONS.get(fulfillment, {})
    allowed_next = allowed_map.get(order.status, [])

    if new_status not in allowed_next:
        raise InvalidStateTransitionError(
            detail=(
                f"Cannot transition order '{order.sequential_id}' from '{order.status}' "
                f"to '{new_status}' under fulfillment mode '{fulfillment}'. "
                f"Allowed transitions: {allowed_next}."
            )
        )

    old_status = order.status
    with transaction.atomic():
        order.status = new_status
        order.version += 1
        order.save(update_fields=["status", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(order.tenant_id),
            action="dining.order.status_transition",
            user_id=actor_id,
            resource_type="DiningOrder",
            resource_id=str(order.id),
            changes={
                "old_status": old_status,
                "new_status": new_status,
                "fulfillment": order.fulfillment,
                "version": order.version,
            },
        )
        return order


def create_menu_category(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> MenuCategory:
    """Creates a new MenuCategory record within tenant scope."""
    with transaction.atomic():
        category = cast(
            MenuCategory,
            MenuCategory.objects.create(
                tenant_id=tenant_id,
                name=data["name"],
                slug=data["slug"],
                description=data.get("description", ""),
                display_order=data.get("display_order", 0),
                is_active=data.get("is_active", True),
            ),
        )
        record_audit_event(
            tenant_id=str(tenant_id),
            action="dining.category.created",
            user_id=actor_id,
            resource_type="MenuCategory",
            resource_id=str(category.id),
            changes={"slug": category.slug, "name": category.name},
        )
        return category


def create_menu_item(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> MenuItem:
    """ADM-MNU-002: Adds a new culinary dish to tenant menu catalog."""
    with transaction.atomic():
        category_id = data.get("category_id")
        if not category_id:
            cat_name = str(data.get("category", "")).strip() or "General"
            cat_slug = slugify(cat_name) or "general"
            category, _ = MenuCategory.objects.get_or_create(
                tenant_id=tenant_id,
                slug=cat_slug,
                defaults={"name": cat_name, "is_active": True},
            )
            category_id = category.id

        raw_slug = str(data.get("slug") or "").strip()
        slug = raw_slug or slugify(str(data["name"])) or f"dish-{secrets.token_hex(4)}"
        if MenuItem.objects.filter(tenant_id=tenant_id, slug=slug).exists():
            slug = f"{slug}-{secrets.token_hex(3)}"

        item = cast(
            MenuItem,
            MenuItem.objects.create(
                tenant_id=tenant_id,
                category_id=category_id,
                name=data["name"],
                slug=slug,
                description=data.get("description", ""),
                price_minor=data["price_minor"],
                currency=data.get("currency", "KES"),
                station=data.get("station", "kitchen"),
                dietary_tags=data.get("dietary_tags", []),
                allergens=data.get("allergens", []),
                image_url=data.get("image_url", ""),
                is_available=data.get("is_available", True),
            ),
        )
        record_audit_event(
            tenant_id=str(tenant_id),
            action="dining.menu_item.created",
            user_id=actor_id,
            resource_type="MenuItem",
            resource_id=str(item.id),
            changes={"slug": item.slug, "name": item.name, "price_minor": item.price_minor},
        )
        return item


def update_menu_item(
    item: MenuItem,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> MenuItem:
    """ADM-MNU-003: Updates dish details, price, recipe, allergens, or station."""
    with transaction.atomic():
        fields = [
            "name",
            "description",
            "price_minor",
            "currency",
            "station",
            "dietary_tags",
            "allergens",
            "image_url",
            "is_available",
        ]
        if "category_id" in data:
            item.category_id = data["category_id"]

        for f in fields:
            if f in data:
                setattr(item, f, data[f])

        item.version += 1
        item.save()

        record_audit_event(
            tenant_id=str(item.tenant_id),
            action="dining.menu_item.updated",
            user_id=actor_id,
            resource_type="MenuItem",
            resource_id=str(item.id),
            changes={"version": item.version},
        )
        return item


def update_table_status(
    table: DiningTable,
    new_status: str,
    actor_id: str | None = None,
) -> DiningTable:
    """ADM-TAB-002: Updates table occupancy status (available, occupied, reserved)."""
    allowed_statuses = ["available", "occupied", "reserved"]
    if new_status not in allowed_statuses:
        raise ValidationError(
            f"Invalid table status '{new_status}'. Allowed values: {allowed_statuses}."
        )

    old_status = table.status
    with transaction.atomic():
        table.status = new_status
        table.version += 1
        table.save(update_fields=["status", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(table.tenant_id),
            action="dining.table.status_updated",
            user_id=actor_id,
            resource_type="DiningTable",
            resource_id=str(table.id),
            changes={
                "table_number": table.table_number,
                "old_status": old_status,
                "new_status": new_status,
                "version": table.version,
            },
        )
        return table


def create_table_reservation(
    tenant_id: UUID | str,
    data: dict[str, Any],
    actor_id: str | None = None,
) -> TableReservation:
    """
    PUB-DIN-004 & ADM-TAB-004: Book dining table reservation.
    Generates reference 'RES-YYYY-XXXX' and unguessable 128-bit access token.
    """
    party_size = int(data.get("party_size", 2))
    if party_size < 1:
        raise ValidationError("partySize must be at least 1 guest.")

    table_id = data.get("table_id")
    table: DiningTable | None = None
    if table_id:
        table = cast(
            DiningTable | None,
            DiningTable.objects.filter(
                tenant_id=tenant_id,
                id=table_id,
                is_active=True,
            ).first(),
        )
        if not table:
            raise NotFoundError(f"Dining table '{table_id}' not found.")

    access_token = secrets.token_urlsafe(32)
    count = TableReservation.objects.filter(tenant_id=tenant_id).count() + 1
    current_year = 2026
    reference = f"RES-{current_year}-{count:04d}"

    with transaction.atomic():
        reservation = cast(
            TableReservation,
            TableReservation.objects.create(
                tenant_id=tenant_id,
                reference=reference,
                access_token=access_token,
                table=table,
                customer_name=data["customer_name"],
                customer_email=data["customer_email"],
                customer_phone=data.get("customer_phone", ""),
                reservation_date=data["reservation_date"],
                slot=data["slot"],
                party_size=party_size,
                seating_area=data.get("seating_area", "main_dining"),
                special_requests=data.get("special_requests", ""),
                status="confirmed",
            ),
        )

        record_audit_event(
            tenant_id=str(tenant_id),
            action="dining.reservation.created",
            user_id=actor_id,
            resource_type="TableReservation",
            resource_id=str(reservation.id),
            changes={
                "reference": reservation.reference,
                "date": str(reservation.reservation_date),
                "slot": reservation.slot,
                "party_size": reservation.party_size,
            },
        )

        enqueue_outbox_message(
            tenant_id=str(tenant_id),
            event_type="dining.reservation.created",
            payload={
                "reservation_id": str(reservation.id),
                "reference": reservation.reference,
                "customer_email": reservation.customer_email,
                "date": str(reservation.reservation_date),
                "slot": reservation.slot,
            },
        )

        return reservation


def update_reservation_status(
    reservation: TableReservation,
    new_status: str,
    actor_id: str | None = None,
) -> TableReservation:
    """Transitions table reservation status with state validation."""
    allowed = ["confirmed", "seated", "completed", "cancelled", "no_show"]
    if new_status not in allowed:
        raise InvalidStateTransitionError(
            detail=f"Invalid reservation status '{new_status}'. Allowed values: {allowed}."
        )

    old_status = reservation.status
    with transaction.atomic():
        reservation.status = new_status
        reservation.version += 1
        reservation.save(update_fields=["status", "version", "updated_at"])

        record_audit_event(
            tenant_id=str(reservation.tenant_id),
            action="dining.reservation.status_updated",
            user_id=actor_id,
            resource_type="TableReservation",
            resource_id=str(reservation.id),
            changes={
                "reference": reservation.reference,
                "old_status": old_status,
                "new_status": new_status,
                "version": reservation.version,
            },
        )
        return reservation
