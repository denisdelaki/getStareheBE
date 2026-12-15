"""Identity, Users, Sessions, and Role-Based Access Control models."""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from core.concurrency.optimistic import ConcurrentUpdateMixin
from tenants.models import Tenant


class UserManager(BaseUserManager["User"]):
    def create_user(
        self,
        email: str,
        password: str | None = None,
        audience: str = "member",
        tenant: Tenant | None = None,
        **extra_fields: object,
    ) -> "User":
        if not email:
            raise ValueError("The Email field must be set.")
        email = self.normalize_email(email).lower()

        # Platform users have null tenant; members and admins require tenant
        if audience != "platform" and tenant is None:
            raise ValueError(f"Tenant is required for user with audience '{audience}'.")

        user = self.model(
            email=email,
            audience=audience,
            tenant=tenant,
            **extra_fields,
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email: str, password: str | None = None, **extra_fields: object
    ) -> "User":
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, audience="platform", tenant=None, **extra_fields)


PLATFORM_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "platform_owner": {
        "tenants:read",
        "tenants:write",
        "tenants:suspend",
        "plans:read",
        "plans:write",
        "billing:read",
        "billing:write",
        "audit:read",
    },
    "platform_support": {
        "tenants:read",
        "plans:read",
        "audit:read",
    },
    "platform_billing": {
        "tenants:read",
        "plans:read",
        "billing:read",
        "billing:write",
    },
}

STAFF_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "catalog.view",
        "catalog:view",
        "catalog.write",
        "catalog:write",
        "rooms:read",
        "rooms.read",
        "rooms:write",
        "rooms.write",
        "bookings:read",
        "bookings.read",
        "bookings:write",
        "bookings.write",
        "orders.read",
        "orders:read",
        "orders.write",
        "orders:write",
        "tables:read",
        "tables.read",
        "tables:write",
        "tables.write",
        "reservations:read",
        "reservations.read",
        "reservations:write",
        "reservations.write",
        "services:read",
        "services.read",
        "services:write",
        "services.write",
        "staff:read",
        "staff.read",
        "staff:write",
        "staff.write",
        "payments:read",
        "payments.read",
        "payments:write",
        "payments.write",
        "guests:read",
        "guests.read",
        "files:upload",
        "files.upload",
    },
    "manager": {
        "catalog.view",
        "catalog:view",
        "catalog.write",
        "catalog:write",
        "rooms:read",
        "rooms.read",
        "rooms:write",
        "rooms.write",
        "bookings:read",
        "bookings.read",
        "bookings:write",
        "bookings.write",
        "orders.read",
        "orders:read",
        "orders.write",
        "orders:write",
        "tables:read",
        "tables.read",
        "tables:write",
        "tables.write",
        "reservations:read",
        "reservations.read",
        "reservations:write",
        "reservations.write",
        "services:read",
        "services.read",
        "services:write",
        "services.write",
        "staff:read",
        "staff.read",
        "staff:write",
        "staff.write",
        "payments:read",
        "payments.read",
        "payments:write",
        "payments.write",
        "guests:read",
        "guests.read",
        "files:upload",
        "files.upload",
    },
    "staff": {
        "catalog.view",
        "catalog:view",
        "rooms:read",
        "rooms.read",
        "bookings:read",
        "bookings.read",
        "orders.read",
        "orders:read",
        "tables:read",
        "tables.read",
        "reservations:read",
        "reservations.read",
        "services:read",
        "services.read",
        "payments:read",
        "payments.read",
        "guests:read",
        "guests.read",
    },
    "reception": {
        "rooms:read",
        "rooms:write",
        "bookings:read",
        "bookings:write",
        "reservations:read",
        "reservations:write",
        "services:read",
        "guests:read",
        "guests.read",
    },
    "kitchen": {
        "orders:read",
        "orders:write",
        "tables:read",
    },
    "housekeeping": {
        "rooms:read",
        "rooms:write",
    },
    "finance": {
        "bookings:read",
        "orders:read",
        "payments:read",
        "payments.read",
        "payments:write",
        "payments.write",
    },
}


class User(AbstractBaseUser, PermissionsMixin, ConcurrentUpdateMixin):
    """
    Custom User model supporting multi-tenant isolation and audience scoping:
    - Same email can exist in different tenants without credential leakage.
    - Audience: 'member' (guests), 'admin' (hotel/restaurant staff), 'platform' (super-admin).
    - Passwords hashed with Argon2id.
    """

    AUDIENCE_CHOICES = [
        ("member", "Member"),
        ("admin", "Admin"),
        ("platform", "Platform"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="users",
        db_index=True,
    )
    audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, db_index=True)
    email = models.EmailField(max_length=255, db_index=True)
    phone = models.CharField(max_length=32, blank=True, null=True, db_index=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=50, blank=True, default="", db_index=True)
    preferences = models.JSONField(default=dict, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=False)
    temp_password_expires_at = models.DateTimeField(null=True, blank=True)
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret = models.CharField(max_length=128, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["audience"]

    class Meta:
        db_table = "identity_users"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "audience", "email"],
                name="unique_tenant_audience_email",
            ),
            models.UniqueConstraint(
                fields=["tenant", "audience", "phone"],
                name="unique_tenant_audience_phone",
                condition=models.Q(phone__isnull=False),
            ),
        ]
        indexes = [
            models.Index(fields=["tenant", "audience", "email"]),
        ]

    @property
    def permissions(self) -> set[str]:
        if self.audience == "platform":
            if self.role in PLATFORM_ROLE_PERMISSIONS:
                return set(PLATFORM_ROLE_PERMISSIONS[self.role])
            if self.is_superuser:
                return set(PLATFORM_ROLE_PERMISSIONS["platform_owner"])
            return set()
        if self.audience == "admin":
            if self.role in STAFF_ROLE_PERMISSIONS:
                return set(STAFF_ROLE_PERMISSIONS[self.role])
            if self.is_staff:
                return set(STAFF_ROLE_PERMISSIONS["admin"])
            return set()
        return set()

    def __str__(self) -> str:
        tenant_slug = self.tenant.slug if self.tenant else "platform"
        return f"{self.email} ({self.audience} @ {tenant_slug})"


class Session(models.Model):
    """
    Opaque server-side session tracking:
    - Stores SHA-256 hash of random 256-bit token (never the plain token).
    - Sliding idle timeout + absolute timeout.
    - Bound to audience and tenant.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_key_hash = models.CharField(max_length=64, unique=True, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    tenant = models.ForeignKey(
        Tenant,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="sessions",
        db_index=True,
    )
    audience = models.CharField(max_length=20, choices=User.AUDIENCE_CHOICES, db_index=True)

    device_hash = models.CharField(max_length=64, blank=True)
    ip_hash = models.CharField(max_length=64, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    idle_expires_at = models.DateTimeField(db_index=True)
    absolute_expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "identity_sessions"
        indexes = [
            models.Index(fields=["session_key_hash", "revoked_at"]),
            models.Index(fields=["user", "revoked_at"]),
        ]

    @property
    def permissions(self) -> set[str]:
        return self.user.permissions

    def __str__(self) -> str:
        return f"Session {self.id} for {self.user.email} ({self.audience})"

    @classmethod
    def hash_token(cls, raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    def is_valid(self) -> bool:
        """Returns True if the session is not revoked and within timeout windows."""
        now = datetime.now(UTC)
        if self.revoked_at is not None:
            return False
        if now >= self.idle_expires_at or now >= self.absolute_expires_at:
            return False
        return True

    def extend_idle(self, minutes: int = 15) -> None:
        """Extends the sliding idle timeout without exceeding the absolute timeout."""
        now = datetime.now(UTC)
        new_idle = now + timedelta(minutes=minutes)
        self.idle_expires_at = min(new_idle, self.absolute_expires_at)
        self.last_seen_at = now
        self.save(update_fields=["idle_expires_at", "last_seen_at"])

    def revoke(self) -> None:
        """Revokes the session."""
        self.revoked_at = datetime.now(UTC)
        self.save(update_fields=["revoked_at"])
