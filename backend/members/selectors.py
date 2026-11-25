"""Selectors (read-only queries) for the members domain."""

import secrets
import string
from typing import cast
from uuid import UUID

from django.db.models import QuerySet

from members.models import (
    MemberConsent,
    MemberFavorite,
    MemberNotification,
    MemberReferral,
)


def list_member_favorites(
    tenant_id: UUID | str,
    user_id: UUID | str,
    category: str | None = None,
) -> QuerySet[MemberFavorite]:
    """Retrieves all bookmarked favorites for a member."""
    qs = MemberFavorite.objects.filter(
        tenant_id=tenant_id,
        user_id=user_id,
    )
    if category:
        qs = qs.filter(category=category)
    return qs.order_by("-created_at")


def get_member_favorite(
    tenant_id: UUID | str,
    user_id: UUID | str,
    favorite_id: UUID | str,
) -> MemberFavorite | None:
    """Retrieves a single favorite by ID."""
    fav = MemberFavorite.objects.filter(
        tenant_id=tenant_id,
        user_id=user_id,
        id=favorite_id,
    ).first()
    return cast(MemberFavorite | None, fav)


def list_member_notifications(
    tenant_id: UUID | str,
    user_id: UUID | str,
    unread_only: bool = False,
) -> QuerySet[MemberNotification]:
    """Retrieves all notifications for a member."""
    qs = MemberNotification.objects.filter(
        tenant_id=tenant_id,
        user_id=user_id,
    )
    if unread_only:
        qs = qs.filter(is_read=False)
    return qs.order_by("-created_at")


def get_member_notification(
    tenant_id: UUID | str,
    user_id: UUID | str,
    notification_id: UUID | str,
) -> MemberNotification | None:
    """Retrieves a single notification by ID."""
    notif = MemberNotification.objects.filter(
        tenant_id=tenant_id,
        user_id=user_id,
        id=notification_id,
    ).first()
    return cast(MemberNotification | None, notif)


def get_or_create_member_referral(
    tenant_id: UUID | str,
    user_id: UUID | str,
    first_name: str = "",
) -> MemberReferral:
    """Retrieves or provisions a member referral record with a unique referral code."""
    referral = MemberReferral.objects.filter(
        tenant_id=tenant_id,
        user_id=user_id,
    ).first()
    if referral:
        return cast(MemberReferral, referral)

    # Generate a readable referral code
    prefix = (first_name[:5].upper() if first_name else "MEMBER").replace(" ", "")
    suffix = "".join(secrets.choice(string.digits) for _ in range(4))
    candidate_code = f"{prefix}-{suffix}"

    referral, _ = MemberReferral.objects.get_or_create(
        tenant_id=tenant_id,
        user_id=user_id,
        defaults={
            "referral_code": candidate_code,
            "total_referred": 0,
            "successful_bookings": 0,
            "reward_balance_minor": 0,
            "currency": "KES",
        },
    )
    return cast(MemberReferral, referral)


def get_or_create_member_consent(
    tenant_id: UUID | str,
    user_id: UUID | str,
) -> MemberConsent:
    """Retrieves or provisions a member consent profile."""
    consent, _ = MemberConsent.objects.get_or_create(
        tenant_id=tenant_id,
        user_id=user_id,
        defaults={
            "marketing_email": False,
            "marketing_sms": False,
            "third_party_analytics": False,
            "essential_cookies": True,
            "consent_history": [],
        },
    )
    return cast(MemberConsent, consent)
