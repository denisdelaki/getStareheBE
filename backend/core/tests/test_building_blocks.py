"""Unit and integration tests for cross-cutting building blocks (Step 4)."""

import json
from decimal import Decimal
from typing import Any

import pytest
from django.test import RequestFactory
from rest_framework import serializers, status
from rest_framework.response import Response

from core.audit.services import record_audit_event
from core.concurrency.optimistic import (
    ConcurrentUpdateMixin,
    add_etag_header,
    check_optimistic_concurrency,
)
from core.crypto.envelope import decrypt_secret, encrypt_secret
from core.errors.catalog import (
    CapabilityDisabledError,
    ErrorCode,
    IdempotencyConflictError,
    PreconditionFailedError,
    ValidationError,
)
from core.errors.handlers import custom_exception_handler
from core.idempotency.middleware import IdempotencyMiddleware
from core.outbox.services import (
    enqueue_outbox_message,
    register_event_handler,
)
from core.outbox.tasks import publish_pending_outbox_messages
from core.pagination.cursor import Base64CursorPagination
from core.permissions.classes import HasCapability
from core.permissions.resolvers import register_capability_resolver
from core.types.money import Money
from core.types.serializers import MoneyMinorField, MoneyObjectField


@pytest.fixture
def rf() -> RequestFactory:
    return RequestFactory()


# ---------------------------------------------------------------------------
# 1. Error Catalog & RFC 9457 Tests
# ---------------------------------------------------------------------------
class TestErrorCatalog:
    def test_custom_exception_handler_rfc9457_structure(self, rf: RequestFactory) -> None:
        exc = ValidationError(
            detail="Invalid payload submitted.",
            fields=[{"path": "email", "code": "INVALID", "message": "Malformed email address."}],
        )
        context = {"request": rf.post("/api/v1/test")}
        response = custom_exception_handler(exc, context)

        assert response is not None
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        data = response.data
        assert "error" in data
        assert data["error"]["code"] == ErrorCode.VALIDATION_ERROR
        assert data["error"]["message"] == "Invalid payload submitted."
        assert len(data["error"]["fields"]) == 1
        assert data["error"]["fields"][0]["path"] == "email"
        assert "traceId" in data["error"]

    def test_precondition_failed_exception_status(self) -> None:
        exc = PreconditionFailedError()
        assert exc.status_code == status.HTTP_412_PRECONDITION_FAILED
        assert exc.default_code == ErrorCode.PRECONDITION_FAILED


# ---------------------------------------------------------------------------
# 2. Money Minor Units Tests
# ---------------------------------------------------------------------------
class TestMoneyType:
    def test_money_creation_and_major_conversion(self) -> None:
        m = Money.from_major("1250.75", currency="KES")
        assert m.amount_minor == 125075
        assert m.to_major() == Decimal("1250.75")
        assert m.format() == "KES 1,250.75"

    def test_money_addition_and_subtraction(self) -> None:
        m1 = Money(10000, "KES")
        m2 = Money(5500, "KES")
        assert (m1 + m2).amount_minor == 15500
        assert (m1 - m2).amount_minor == 4500

    def test_currency_mismatch_raises_error(self) -> None:
        m_kes = Money(1000, "KES")
        m_usd = Money(1000, "USD")
        with pytest.raises(ValueError, match="Currency mismatch"):
            _ = m_kes + m_usd

    def test_bankers_rounding_multiplication(self) -> None:
        # 16% VAT on KES 105.50 (10550 minor): 10550 * 0.16 = 1688.0 -> 1688 minor
        price = Money(10550, "KES")
        tax = price * Decimal("0.16")
        assert tax.amount_minor == 1688

        # Half to even rounding check: 2.5 rounds to 2, 3.5 rounds to 4
        m1 = Money(10, "KES")
        assert (m1 * Decimal("0.25")).amount_minor == 2  # 2.5 -> 2 (even)
        assert (m1 * Decimal("0.35")).amount_minor == 4  # 3.5 -> 4 (even)

    def test_penny_exact_split(self) -> None:
        # Split 100 minor units (KES 1.00) among 3 guests: 34 + 33 + 33 = 100
        total = Money(100, "KES")
        shares = total.split(3)
        assert len(shares) == 3
        assert shares[0].amount_minor == 34
        assert shares[1].amount_minor == 33
        assert shares[2].amount_minor == 33
        assert sum(s.amount_minor for s in shares) == total.amount_minor

    def test_money_fields_serialization(self) -> None:
        field = MoneyMinorField()
        assert field.to_representation(50000) == 50000
        assert field.to_internal_value(50000) == 50000
        with pytest.raises(serializers.ValidationError):
            field.to_internal_value(-100)

        obj_field = MoneyObjectField()
        rep = obj_field.to_representation(Money(120000, "KES"))
        assert rep == {"amountMinor": 120000, "currency": "KES", "formatted": "KES 1,200.00"}


# ---------------------------------------------------------------------------
# 3. Envelope Encryption Tests
# ---------------------------------------------------------------------------
class TestEnvelopeEncryption:
    def test_encrypt_and_decrypt_secret_roundtrip(self) -> None:
        secret = "mpesa_live_consumer_secret_key_123456789"
        tenant_id = "f47ac10b-58cc-4372-a567-0e02b2c3d479"

        encrypted = encrypt_secret(secret, associated_data=tenant_id)
        assert encrypted != secret
        assert isinstance(encrypted, str)

        decrypted = decrypt_secret(encrypted, associated_data=tenant_id)
        assert decrypted == secret

    def test_decrypt_fails_with_wrong_associated_data(self) -> None:
        secret = "stripe_api_secret_sk_live_99999"
        encrypted = encrypt_secret(secret, associated_data="tenant_a")

        with pytest.raises(
            ValueError, match="Ciphertext decryption or authentication tag verification failed"
        ):
            decrypt_secret(encrypted, associated_data="tenant_b")

    def test_decrypt_fails_with_tampered_envelope(self) -> None:
        with pytest.raises(ValueError, match="Invalid encryption envelope format"):
            decrypt_secret("not-a-valid-base64-json-envelope")


# ---------------------------------------------------------------------------
# 4. Idempotency Middleware & Replay Tests
# ---------------------------------------------------------------------------
class TestIdempotency:
    def test_idempotent_replay_and_conflict(self, rf: RequestFactory) -> None:
        calls = 0

        def dummy_view(request: object) -> Response:
            nonlocal calls
            calls += 1
            return Response(
                {"result": "created", "call_count": calls},
                status=status.HTTP_201_CREATED,
            )

        middleware = IdempotencyMiddleware(dummy_view)
        key = "idem-test-uuid-123456"

        # Request 1: Executed
        req1 = rf.post(
            "/api/v1/booking/charge",
            data=json.dumps({"amount": 1000}),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=key,
        )
        resp1 = middleware(req1)
        assert resp1.status_code == 201
        assert calls == 1
        assert "Idempotent-Replay" not in resp1

        # Request 2: Same key and payload -> Replayed from cache without calling view
        req2 = rf.post(
            "/api/v1/booking/charge",
            data=json.dumps({"amount": 1000}),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=key,
        )
        resp2 = middleware(req2)
        assert resp2.status_code == 201
        assert calls == 1  # Not executed again
        assert resp2.headers.get("Idempotent-Replay") == "true"

        # Request 3: Same key with DIFFERENT payload -> 409 IDEMPOTENCY_CONFLICT
        req3 = rf.post(
            "/api/v1/booking/charge",
            data=json.dumps({"amount": 2000}),
            content_type="application/json",
            HTTP_IDEMPOTENCY_KEY=key,
        )
        with pytest.raises(IdempotencyConflictError, match="different request payload"):
            middleware(req3)


# ---------------------------------------------------------------------------
# 5. Concurrency & ETag Tests
# ---------------------------------------------------------------------------
class DummyEntity(ConcurrentUpdateMixin):
    class Meta:
        app_label = "core"


class TestOptimisticConcurrency:
    def test_etag_generation_and_if_match_matching(self, rf: RequestFactory) -> None:
        entity = DummyEntity(version=3)
        assert entity.get_etag() == '"3"'

        # Matching If-Match succeeds
        req = rf.patch("/api/v1/rooms/1", HTTP_IF_MATCH='"3"')
        check_optimistic_concurrency(entity, req)

        # Weak ETag format W/"3" matches
        req_weak = rf.patch("/api/v1/rooms/1", HTTP_IF_MATCH='W/"3"')
        check_optimistic_concurrency(entity, req_weak)

        # Wildcard * matches
        req_star = rf.patch("/api/v1/rooms/1", HTTP_IF_MATCH="*")
        check_optimistic_concurrency(entity, req_star)

        # Stale ETag raises 412 PRECONDITION_FAILED
        req_stale = rf.patch("/api/v1/rooms/1", HTTP_IF_MATCH='"2"')
        with pytest.raises(PreconditionFailedError, match="Resource has been modified"):
            check_optimistic_concurrency(entity, req_stale)

    def test_missing_if_match_raises_428(self, rf: RequestFactory) -> None:
        entity = DummyEntity(version=5)
        req = rf.patch("/api/v1/rooms/1")

        # Missing If-Match raises 428 PRECONDITION_REQUIRED
        from core.errors.catalog import PreconditionRequiredError

        with pytest.raises(PreconditionRequiredError, match="If-Match"):
            check_optimistic_concurrency(entity, req)

    def test_add_etag_header(self) -> None:
        entity = DummyEntity(version=7)
        resp = Response({"ok": True})
        add_etag_header(resp, entity)
        assert resp["ETag"] == '"7"'


# ---------------------------------------------------------------------------
# 6. Base64 Cursor Pagination Tests
# ---------------------------------------------------------------------------
class TestCursorPagination:
    def test_cursor_envelope_structure(self, rf: RequestFactory) -> None:
        pagination = Base64CursorPagination()
        data = [{"id": 1}, {"id": 2}]
        req = rf.get("/api/v1/items?limit=10")
        paginator: Any = pagination
        paginator.request = req
        resp = pagination.get_paginated_response(data)

        assert resp.data == {
            "items": data,
            "nextCursor": None,
            "hasMore": False,
        }


# ---------------------------------------------------------------------------
# 7. Capabilities & Permissions Tests
# ---------------------------------------------------------------------------
class TestPermissions:
    def test_has_capability_enforcement(self, rf: RequestFactory) -> None:
        # Register test capability resolver
        active_caps = {"lodging", "dining"}
        register_capability_resolver(lambda t_id, cap: cap in active_caps)

        perm = HasCapability("lodging")()
        req = rf.get("/api/v1/rooms")
        req.tenant_id = "test-tenant-uuid"  # type: ignore[attr-defined]
        assert perm.has_permission(req, None) is True  # type: ignore[arg-type]

        # Capability disabled raises CapabilityDisabledError (403)
        perm_disabled = HasCapability("experiences")()
        with pytest.raises(CapabilityDisabledError, match="experiences"):
            perm_disabled.has_permission(req, None)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 8. Audit Event Immutability Tests
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestAuditEvent:
    def test_audit_event_is_append_only(self) -> None:
        event = record_audit_event(
            action="ROOM_STATUS_UPDATED",
            resource_type="Room",
            resource_id="101",
            changes={"status": ["available", "occupied"]},
        )
        assert event.id is not None
        assert event.action == "ROOM_STATUS_UPDATED"

        # Updating existing record must fail
        with pytest.raises(ValueError, match="append-only and cannot be modified"):
            event.action = "TAMPERED_ACTION"
            event.save()

        # Deleting record must fail
        with pytest.raises(PermissionError, match="cannot be deleted"):
            event.delete()


# ---------------------------------------------------------------------------
# 9. Transactional Outbox Tests
# ---------------------------------------------------------------------------
@pytest.mark.django_db
class TestOutboxPattern:
    def test_outbox_message_lifecycle(self) -> None:
        dispatched: list[dict[str, object]] = []

        def test_handler(
            event_type: str, payload: dict[str, object], tenant_id: str | None
        ) -> None:
            dispatched.append({"event_type": event_type, "payload": payload})

        register_event_handler("booking.created", test_handler)

        msg = enqueue_outbox_message(
            event_type="booking.created",
            payload={"booking_id": "b-123", "amount": 50000},
        )
        assert msg.status == "pending"

        count = publish_pending_outbox_messages(batch_size=10)
        assert count == 1

        msg.refresh_from_db()
        assert msg.status == "published"
        assert msg.published_at is not None
        assert len(dispatched) == 1
        payload = dispatched[0]["payload"]
        assert isinstance(payload, dict)
        assert payload["booking_id"] == "b-123"
