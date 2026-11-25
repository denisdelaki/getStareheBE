"""Mutation services (business logic) for the members domain."""

from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID

from django.db import transaction

from core.audit.services import record_audit_event
from core.errors.catalog import NotFoundError
from members.models import (
    MemberConsent,
    MemberFavorite,
    MemberNotification,
)
from members.selectors import (
    get_member_favorite,
    get_member_notification,
    get_or_create_member_consent,
)


def add_member_favorite(
    tenant_id: UUID | str,
    user_id: UUID | str,
    category: str,
    title: str,
    subtitle: str = "",
    image_url: str = "",
    rate: str = "",
    link: str = "",
    item_id: str = "",
    metadata: dict[str, Any] | None = None,
) -> MemberFavorite:
    """
    MEM-FAV-002: Adds an item to member saved favorites or updates existing.
    """
    link_val = link or f"/{category}/{item_id}" if item_id else f"/{category}/{title}"
    favorite = MemberFavorite.objects.filter(
        tenant_id=tenant_id,
        user_id=user_id,
        category=category,
        link=link_val,
    ).first()

    if favorite:
        favorite.title = title
        favorite.subtitle = subtitle
        favorite.image_url = image_url
        favorite.rate = rate
        favorite.metadata = metadata or {}
        favorite.version += 1
        favorite.save(
            update_fields=[
                "title",
                "subtitle",
                "image_url",
                "rate",
                "metadata",
                "version",
                "updated_at",
            ]
        )
        return cast(MemberFavorite, favorite)

    favorite = MemberFavorite.objects.create(
        tenant_id=tenant_id,
        user_id=user_id,
        category=category,
        item_id=item_id,
        title=title,
        subtitle=subtitle,
        image_url=image_url,
        rate=rate,
        link=link_val,
        metadata=metadata or {},
    )
    return cast(MemberFavorite, favorite)


def remove_member_favorite(
    tenant_id: UUID | str,
    user_id: UUID | str,
    favorite_id: UUID | str,
) -> None:
    """
    MEM-FAV-003: Removes a favorite item.
    """
    fav = get_member_favorite(tenant_id, user_id, favorite_id)
    if not fav:
        raise NotFoundError("Favorite item not found.")
    fav.delete()


def create_member_notification(
    tenant_id: UUID | str,
    user_id: UUID | str,
    title: str,
    message: str,
    notification_type: str = "info",
    action_url: str = "",
) -> MemberNotification:
    """
    Creates an in-app notification for a member.
    """
    notif = MemberNotification.objects.create(
        tenant_id=tenant_id,
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        action_url=action_url,
    )
    return cast(MemberNotification, notif)


def mark_notification_as_read(
    tenant_id: UUID | str,
    user_id: UUID | str,
    notification_id: UUID | str,
) -> MemberNotification:
    """
    MBR-NTF-002: Marks a notification as read.
    """
    notif = get_member_notification(tenant_id, user_id, notification_id)
    if not notif:
        raise NotFoundError("Notification not found.")

    if not notif.is_read:
        notif.is_read = True
        notif.read_at = datetime.now(UTC)
        notif.version += 1
        notif.save(update_fields=["is_read", "read_at", "version", "updated_at"])

    return notif


def update_member_consent(
    tenant_id: UUID | str,
    user_id: UUID | str,
    marketing_email: bool | None = None,
    marketing_sms: bool | None = None,
    third_party_analytics: bool | None = None,
    actor_ip: str = "",
) -> MemberConsent:
    """
    MBR-CNS-001: Updates member consent preferences with GDPR audit log.
    """
    with transaction.atomic():
        consent = get_or_create_member_consent(tenant_id, user_id)
        now_iso = datetime.now(UTC).isoformat()

        changes: dict[str, Any] = {}
        if marketing_email is not None and consent.marketing_email != marketing_email:
            changes["marketing_email"] = {"from": consent.marketing_email, "to": marketing_email}
            consent.marketing_email = marketing_email

        if marketing_sms is not None and consent.marketing_sms != marketing_sms:
            changes["marketing_sms"] = {"from": consent.marketing_sms, "to": marketing_sms}
            consent.marketing_sms = marketing_sms

        if (
            third_party_analytics is not None
            and consent.third_party_analytics != third_party_analytics
        ):
            changes["third_party_analytics"] = {
                "from": consent.third_party_analytics,
                "to": third_party_analytics,
            }
            consent.third_party_analytics = third_party_analytics

        if changes:
            history = list(consent.consent_history)
            history.append(
                {
                    "timestamp": now_iso,
                    "changes": changes,
                    "actor_ip": actor_ip,
                }
            )
            consent.consent_history = history
            consent.version += 1
            consent.save(
                update_fields=[
                    "marketing_email",
                    "marketing_sms",
                    "third_party_analytics",
                    "consent_history",
                    "version",
                    "updated_at",
                ]
            )

            record_audit_event(
                tenant_id=str(tenant_id),
                action="member.consent.updated",
                user_id=str(user_id),
                resource_type="MemberConsent",
                resource_id=str(consent.id),
                changes=changes,
            )

        return consent
