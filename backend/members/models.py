"""Members domain models: Favorites, Notifications, Referrals, and Consent."""

from django.db import models

from core.concurrency.optimistic import ConcurrentUpdateMixin
from core.tenancy.models import TenantOwnedModel


class MemberFavorite(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Member saved bookmark (stays, experiences, comparisons, menu items).
    MEM-FAV-001, MEM-FAV-002, MEM-FAV-003.
    """

    user_id = models.UUIDField(db_index=True)
    category = models.CharField(max_length=50, default="stays", db_index=True)
    item_id = models.CharField(max_length=100, blank=True, default="", db_index=True)
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True, default="")
    image_url = models.CharField(max_length=1000, blank=True, default="")
    rate = models.CharField(max_length=100, blank=True, default="")
    link = models.CharField(max_length=500, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "members_favorites"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "user_id", "category"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "user_id", "category", "link"],
                name="unique_tenant_member_favorite_item",
            )
        ]

    def __str__(self) -> str:
        return f"{self.category}: {self.title} (User: {self.user_id})"


class MemberNotification(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    In-app and push notification delivered to a member.
    MBR-NTF-001, MBR-NTF-002.
    """

    user_id = models.UUIDField(db_index=True)
    title = models.CharField(max_length=255)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, default="info")
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    action_url = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "members_notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "user_id", "is_read", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"Notification to {self.user_id}: {self.title} (read={self.is_read})"


class MemberReferral(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Member referral code, stats, and rewards tier balance.
    MBR-REF-001.
    """

    user_id = models.UUIDField(db_index=True)
    referral_code = models.CharField(max_length=32, db_index=True)
    total_referred = models.PositiveIntegerField(default=0)
    successful_bookings = models.PositiveIntegerField(default=0)
    reward_balance_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="KES")

    class Meta:
        db_table = "members_referrals"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "user_id"],
                name="unique_tenant_member_referral",
            ),
            models.UniqueConstraint(
                fields=["tenant_id", "referral_code"],
                name="unique_tenant_referral_code",
            ),
        ]

    def __str__(self) -> str:
        return f"Referral {self.referral_code} (User {self.user_id})"


class MemberConsent(TenantOwnedModel, ConcurrentUpdateMixin):
    """
    Member consent history and privacy preferences (GDPR/DPA).
    MBR-CNS-001.
    """

    user_id = models.UUIDField(db_index=True)
    marketing_email = models.BooleanField(default=False)
    marketing_sms = models.BooleanField(default=False)
    third_party_analytics = models.BooleanField(default=False)
    essential_cookies = models.BooleanField(default=True)
    consent_history = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "members_consents"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "user_id"],
                name="unique_tenant_member_consent",
            )
        ]

    def __str__(self) -> str:
        return f"Consent for user {self.user_id}"
