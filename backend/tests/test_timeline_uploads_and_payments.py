"""Integration tests for Timeline matrix, Presigned Uploads, Checkout and Webhooks.

ADM-BKG-002, UPL-001, PUB-PAY-001..002, WH-PAY-001..002.
"""

from datetime import date, timedelta
from typing import cast
from uuid import uuid4

import pytest
from django.test import Client, RequestFactory
from rest_framework import status

from booking.models import Booking
from catalog.models import Room, RoomType
from core.testing.client import TenantClient
from identity.models import User
from identity.services import create_session
from payments.models import PaymentTransaction
from tenants.models import Tenant


@pytest.fixture
def hotel_staff_user(hotel_tenant: Tenant) -> User:
    return User.objects.create_user(
        email="manager@hotela.com",
        password="HotelManager123!",
        first_name="Alice",
        last_name="Manager",
        audience="admin",
        role="manager",
        tenant=hotel_tenant,
        is_staff=True,
    )


@pytest.fixture
def hotel_staff_client(hotel_staff_user: User, rf: RequestFactory) -> TenantClient:
    req = rf.get("/")
    _, raw_token, csrf_token = create_session(hotel_staff_user, audience="admin", request=req)
    return TenantClient(
        host="hotela.getstarehe.com",
        session_token=raw_token,
        audience="admin",
        csrf_token=csrf_token,
    )


@pytest.fixture
def sample_room_and_booking(hotel_tenant: Tenant) -> tuple[Room, Booking]:
    room_type = cast(
        RoomType,
        RoomType.unscoped.create(
            tenant_id=hotel_tenant.id,
            name="Serena Mountain Villa",
            slug="serena-mountain-villa",
            base_occupancy=2,
            max_occupancy=4,
            base_price_minor=3500000,
            currency="KES",
            is_published=True,
        ),
    )
    room = cast(
        Room,
        Room.unscoped.create(
            tenant_id=hotel_tenant.id,
            room_type=room_type,
            room_number="V-101",
            floor="1",
            status="available",
        ),
    )
    today = date.today()
    booking = cast(
        Booking,
        Booking.unscoped.create(
            tenant_id=hotel_tenant.id,
            reference="SH-TIMELINE-01",
            access_token=uuid4().hex,
            room_type=room_type,
            room_title=room_type.name,
            room_slug=room_type.slug,
            assigned_room=room,
            check_in=today + timedelta(days=2),
            check_out=today + timedelta(days=5),
            adults=2,
            children=0,
            nights=3,
            subtotal_minor=10500000,
            tax_minor=1890000,
            total_minor=12390000,
            currency="KES",
            guest_first_name="David",
            guest_last_name="Livingstone",
            guest_email="david@expedition.org",
            guest_phone="+254700987654",
            status="confirmed",
        ),
    )
    return room, booking


@pytest.mark.django_db
class TestBookingTimeline:
    def test_admin_get_timeline_success(
        self,
        hotel_staff_client: TenantClient,
        sample_room_and_booking: tuple[Room, Booking],
    ) -> None:
        """ADM-BKG-002: Staff can view room booking timeline matrix."""
        room, booking = sample_room_and_booking
        res = hotel_staff_client.get("/api/v1/admin/bookings/timeline")
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert len(data) >= 1
        room_row = next((r for r in data if r["roomNumber"] == room.room_number), None)
        assert room_row is not None
        assert len(room_row["bars"]) == 1
        bar = room_row["bars"][0]
        assert bar["bookingId"] == str(booking.id)
        assert bar["guestName"] == "David Livingstone"
        assert bar["startDate"] == booking.check_in.isoformat()
        assert bar["endDate"] == booking.check_out.isoformat()
        assert bar["status"] == "confirmed"
        assert bar["color"] == "dark"
        assert res.headers.get("ETag") is not None

    def test_timeline_capability_gating_rejects_dining_only_tenant(
        self,
        dining_tenant: Tenant,
        rf: RequestFactory,
    ) -> None:
        """Dining-only tenant staff cannot access lodging timeline matrix."""
        user = User.objects.create_user(
            email="chef@dining.com",
            password="ChefPass123!",
            audience="admin",
            role="admin",
            tenant=dining_tenant,
            is_staff=True,
        )
        req = rf.get("/")
        _, raw_token, csrf_token = create_session(user, audience="admin", request=req)
        client = TenantClient(
            host="dining.getstarehe.com",
            session_token=raw_token,
            audience="admin",
            csrf_token=csrf_token,
        )
        res = client.get("/api/v1/admin/bookings/timeline")
        assert res.status_code == status.HTTP_403_FORBIDDEN
        assert res.json()["error"]["code"] == "CAPABILITY_DISABLED"


@pytest.mark.django_db
class TestPresignedUploads:
    def test_admin_presigned_upload_success(
        self,
        hotel_staff_client: TenantClient,
    ) -> None:
        """ADM-UPL-001: Staff can request presigned S3 upload URL."""
        res = hotel_staff_client.post(
            "/api/v1/admin/files/signed-upload",
            data={
                "fileName": "suite_terrace_view.jpg",
                "contentType": "image/jpeg",
                "folder": "rooms",
            },
        )
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert "uploadUrl" in data
        assert "objectKey" in data
        assert "tenants/" in data["objectKey"]
        assert "rooms/" in data["objectKey"]
        assert "suite_terrace_view.jpg" in data["objectKey"]
        assert data["expiresIn"] == 900

    def test_public_presigned_upload_success(
        self,
    ) -> None:
        """PUB-UPL-001: Public guests can request presigned upload URL for attachments."""
        client = TenantClient(host="hotela.getstarehe.com", audience="public")
        res = client.post(
            "/api/v1/public/files/signed-upload",
            data={
                "fileName": "passport_scan.pdf",
                "contentType": "application/pdf",
            },
        )
        assert res.status_code == status.HTTP_200_OK
        data = res.json()
        assert "uploadUrl" in data
        assert "guest_attachments/" in data["objectKey"]
        assert "passport_scan.pdf" in data["objectKey"]


@pytest.mark.django_db
class TestCheckoutAndWebhooks:
    def test_payment_initiation_and_status_polling(
        self,
        hotel_tenant: Tenant,
        sample_room_and_booking: tuple[Room, Booking],
    ) -> None:
        """PUB-PAY-001 & PUB-PAY-002: Initiate checkout and poll transaction status."""
        _, booking = sample_room_and_booking
        # Set booking to pending_payment hold
        booking.status = "pending_payment"
        booking.save(update_fields=["status"])

        client = TenantClient(host="hotela.getstarehe.com", audience="public")

        # 1. Initiate M-Pesa STK push
        res = client.post(
            "/api/v1/public/payments/initiate",
            data={
                "bookingId": str(booking.id),
                "method": "mpesa",
                "phoneNumber": "+254712345678",
            },
        )
        assert res.status_code == status.HTTP_201_CREATED
        data = res.json()
        assert data["status"] == "pending"
        assert data["amountMinor"] == booking.total_minor
        assert data["currency"] == "KES"
        assert "STK push prompt sent to +254712345678" in data["checkoutInstructions"]
        payment_id = data["paymentId"]

        # 2. Poll payment status
        poll_res = client.get(f"/api/v1/public/payments/{payment_id}/status")
        assert poll_res.status_code == status.HTTP_200_OK
        poll_data = poll_res.json()
        assert poll_data["paymentId"] == payment_id
        assert poll_data["status"] == "pending"
        assert poll_data["isCompleted"] is False

    def test_mpesa_daraja_callback_confirms_booking(
        self,
        hotel_tenant: Tenant,
        sample_room_and_booking: tuple[Room, Booking],
    ) -> None:
        """WH-PAY-001: Successful Daraja STK callback marks transaction succeeded."""
        _, booking = sample_room_and_booking
        booking.status = "pending_payment"
        booking.save(update_fields=["status"])

        client = TenantClient(host="hotela.getstarehe.com", audience="public")
        init_res = client.post(
            "/api/v1/public/payments/initiate",
            data={
                "bookingId": str(booking.id),
                "method": "mpesa",
                "phoneNumber": "+254700000000",
            },
        )
        payment_data = init_res.json()
        checkout_req_id = payment_data["gatewayReference"]

        # Simulate inbound Safaricom webhook
        raw_client = Client()
        daraja_payload = {
            "Body": {
                "stkCallback": {
                    "MerchantRequestID": "29115-34620561-1",
                    "CheckoutRequestID": checkout_req_id,
                    "ResultCode": 0,
                    "ResultDesc": "The service request is processed successfully.",
                    "CallbackMetadata": {
                        "Item": [
                            {"Name": "Amount", "Value": 123900.00},
                            {"Name": "MpesaReceiptNumber", "Value": "NLJ7RT61SV"},
                            {"Name": "PhoneNumber", "Value": 254700000000},
                        ]
                    },
                }
            }
        }
        wh_res = raw_client.post(
            "/webhooks/payments/mpesa",
            data=daraja_payload,
            content_type="application/json",
        )
        assert wh_res.status_code == status.HTTP_200_OK
        assert wh_res.json() == {"ResultCode": 0, "ResultDesc": "Accepted"}

        # Verify transaction transitioned to succeeded
        tx = PaymentTransaction.unscoped.get(gateway_reference=checkout_req_id)
        assert tx.status == "succeeded"

        # Verify booking automatically confirmed
        booking.refresh_from_db()
        assert booking.status == "confirmed"

    def test_stripe_webhook_confirms_booking(
        self,
        hotel_tenant: Tenant,
        sample_room_and_booking: tuple[Room, Booking],
    ) -> None:
        """WH-PAY-002: Inbound Stripe payment_intent.succeeded webhook confirms booking."""
        _, booking = sample_room_and_booking
        booking.status = "pending_payment"
        booking.save(update_fields=["status"])

        client = TenantClient(host="hotela.getstarehe.com", audience="public")
        init_res = client.post(
            "/api/v1/public/payments/initiate",
            data={
                "bookingId": str(booking.id),
                "method": "card",
            },
        )
        payment_data = init_res.json()
        intent_id = payment_data["gatewayReference"]

        raw_client = Client()
        stripe_payload = {
            "type": "payment_intent.succeeded",
            "data": {
                "object": {
                    "id": intent_id,
                    "amount": booking.total_minor,
                    "currency": "kes",
                    "status": "succeeded",
                }
            },
        }
        wh_res = raw_client.post(
            "/webhooks/payments/stripe",
            data=stripe_payload,
            content_type="application/json",
        )
        assert wh_res.status_code == status.HTTP_200_OK
        assert wh_res.json() == {"received": True}

        # Verify transaction and booking
        tx = PaymentTransaction.unscoped.get(gateway_reference=intent_id)
        assert tx.status == "succeeded"

        booking.refresh_from_db()
        assert booking.status == "confirmed"

    def test_cross_tenant_payment_isolation(
        self,
        other_tenant: Tenant,
    ) -> None:
        """Guest on Tenant A cannot poll transaction belonging to Tenant B."""
        foreign_tx = cast(
            PaymentTransaction,
            PaymentTransaction.unscoped.create(
                tenant_id=other_tenant.id,
                reference="PAY-FOREIGN-01",
                amount_minor=500000,
                currency="KES",
                status="pending",
                gateway="mpesa",
                gateway_reference="ws_CO_foreign_01",
            ),
        )
        client = TenantClient(host="hotela.getstarehe.com", audience="public")
        res = client.get(f"/api/v1/public/payments/{foreign_tx.id}/status")
        assert res.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
class TestAdminPaymentsOperations:
    def test_admin_payments_list_and_refund_tenant_scoped(
        self,
        hotel_tenant: Tenant,
        other_tenant: Tenant,
        hotel_staff_client: TenantClient,
        sample_room_and_booking: tuple[Room, Booking],
    ) -> None:
        """ADM-PAY-001 & ADM-PAY-002: Admin sees only own tenant transactions, KPIs, and refunds."""
        _, booking = sample_room_and_booking

        paid_tx = cast(
            PaymentTransaction,
            PaymentTransaction.unscoped.create(
                tenant_id=hotel_tenant.id,
                reference="PAY-HOTELA-PAID",
                booking_id=booking.id,
                amount_minor=12390000,
                currency="KES",
                gateway="mpesa",
                payment_method="mpesa_stk",
                status="succeeded",
                gateway_reference="ws_CO_hotela_paid",
                phone_number="+254700987654",
            ),
        )
        PaymentTransaction.unscoped.create(
            tenant_id=hotel_tenant.id,
            reference="PAY-HOTELA-PEND",
            amount_minor=500000,
            currency="KES",
            gateway="stripe",
            payment_method="card",
            status="pending",
            gateway_reference="pi_hotela_pend",
            metadata={"guestName": "Amina Hassan", "description": "Spa reservation deposit"},
        )
        foreign_tx = cast(
            PaymentTransaction,
            PaymentTransaction.unscoped.create(
                tenant_id=other_tenant.id,
                reference="PAY-HOTELB-FOREIGN",
                amount_minor=9990000,
                currency="KES",
                gateway="mpesa",
                payment_method="mpesa_stk",
                status="succeeded",
                gateway_reference="ws_CO_hotelb_foreign",
                metadata={"guestName": "Foreign Guest"},
            ),
        )

        # 1. List payments for Tenant A
        list_res = hotel_staff_client.get("/api/v1/admin/payments")
        assert list_res.status_code == status.HTTP_200_OK
        payload = list_res.json()
        refs = [item["reference"] for item in payload["items"]]
        assert "PAY-HOTELA-PAID" in refs
        assert "PAY-HOTELA-PEND" in refs
        assert "PAY-HOTELB-FOREIGN" not in refs

        paid_item = next(
            item for item in payload["items"] if item["reference"] == "PAY-HOTELA-PAID"
        )
        assert paid_item["guestName"] == "David Livingstone"
        assert "Serena Mountain Villa" in paid_item["description"]
        assert paid_item["displayStatus"] == "Paid"
        assert paid_item["amount"] == 123900.0

        summary = payload["summary"]
        assert summary["collectedMinor"] == 12390000
        assert summary["pendingMinor"] == 500000
        assert summary["pendingCount"] == 1
        assert summary["refundedMinor"] == 0
        assert summary["refundedCount"] == 0
        assert summary["totalCount"] == 2
        assert summary["successRate"] == 100.0

        # 2. Cross-tenant refund is rejected with 404
        cross_refund = hotel_staff_client.post(
            f"/api/v1/admin/payments/{foreign_tx.id}/refund",
            data={"reason": "Should not access other tenant"},
        )
        assert cross_refund.status_code == status.HTTP_404_NOT_FOUND

        # 3. Refund Tenant A's settled transaction
        refund_res = hotel_staff_client.post(
            f"/api/v1/admin/payments/{paid_tx.id}/refund",
            data={"reason": "Guest cancelled itinerary"},
        )
        assert refund_res.status_code == status.HTTP_200_OK
        refund_data = refund_res.json()
        assert refund_data["payment"]["status"] == "refunded"
        assert refund_data["payment"]["displayStatus"] == "Refunded"
        assert refund_data["payment"]["refundReason"] == "Guest cancelled itinerary"
        assert refund_data["summary"]["collectedMinor"] == 0
        assert refund_data["summary"]["refundedMinor"] == 12390000
        assert refund_data["summary"]["refundedCount"] == 1

        # 4. Double-refund is rejected with 400
        repeat_res = hotel_staff_client.post(
            f"/api/v1/admin/payments/{paid_tx.id}/refund",
            data={"reason": "Duplicate refund attempt"},
        )
        assert repeat_res.status_code == status.HTTP_400_BAD_REQUEST

    def test_admin_guests_list_tenant_scoped(
        self,
        hotel_tenant: Tenant,
        other_tenant: Tenant,
        hotel_staff_client: TenantClient,
        sample_room_and_booking: tuple[Room, Booking],
    ) -> None:
        """ADM-GST-001: Admin guests returns only active tenant members and booking guests."""
        User.objects.create_user(
            email="member.a@example.com",
            password="MemberPassword123!",
            first_name="Amina",
            last_name="TenantA",
            audience="member",
            tenant=hotel_tenant,
        )
        User.objects.create_user(
            email="member.b@example.com",
            password="MemberPassword123!",
            first_name="Other",
            last_name="TenantB",
            audience="member",
            tenant=other_tenant,
        )

        res = hotel_staff_client.get("/api/v1/admin/guests")
        assert res.status_code == status.HTTP_200_OK
        items = res.json()["items"]
        emails = {g["email"] for g in items}
        assert "member.a@example.com" in emails
        assert "david@expedition.org" in emails
        assert "member.b@example.com" not in emails

        david = next(g for g in items if g["email"] == "david@expedition.org")
        assert david["staysCount"] == 1
        assert david["lifetimeValue"] == 123900.0
