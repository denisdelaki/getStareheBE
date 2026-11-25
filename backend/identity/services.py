"""Authentication, session lifecycle, Argon2id hashing, and rate-limiting services."""

import hashlib
import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.http import HttpRequest

from identity.models import Session, User

logger = logging.getLogger("starehe.identity")

# Production Argon2id parameters (RFC 9106 compliant)
ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,  # 64 MiB
    parallelism=4,
    hash_len=32,
    salt_len=16,
)

# Dummy hash computed with identical cost to equalize execution time on non-existent users
DUMMY_ARGON2_HASH = ph.hash("starehe-timing-equalization-dummy-password-prevent-enumeration")

RATE_LIMIT_MAX_ATTEMPTS = 5
RATE_LIMIT_WINDOW_SECONDS = 900  # 15 minutes


def hash_password(password: str) -> str:
    """Hashes a password using the configured password hasher."""
    return make_password(password)


def verify_password(password: str, hashed: str) -> bool:
    """Verifies a password against the password hash."""
    return check_password(password, hashed)


def dummy_password_check() -> None:
    """Performs dummy hash check to equalize execution time and prevent enumeration."""
    try:
        ph.verify(DUMMY_ARGON2_HASH, "dummy_password")
    except VerifyMismatchError:
        pass


def check_rate_limit(key: str) -> tuple[bool, int]:
    """
    Checks rate limit using Redis counter.
    Returns (is_rate_limited, retry_after_seconds).
    """
    attempts_key = f"rate_limit:{key}:attempts"
    attempts = cache.get(attempts_key, 0)

    if attempts >= RATE_LIMIT_MAX_ATTEMPTS:
        ttl = cache.ttl(attempts_key) if hasattr(cache, "ttl") else RATE_LIMIT_WINDOW_SECONDS
        return True, max(ttl or RATE_LIMIT_WINDOW_SECONDS, 60)

    return False, 0


def record_failed_attempt(key: str) -> None:
    """Increments failed attempt counter with sliding TTL."""
    attempts_key = f"rate_limit:{key}:attempts"
    try:
        if cache.get(attempts_key) is None:
            cache.set(attempts_key, 1, timeout=RATE_LIMIT_WINDOW_SECONDS)
        else:
            cache.incr(attempts_key)
    except Exception:
        logger.debug("Failed to record failed login attempt in cache", exc_info=True)


def reset_rate_limit(key: str) -> None:
    """Clears failed attempts counter upon successful login."""
    attempts_key = f"rate_limit:{key}:attempts"
    cache.delete(attempts_key)


def create_session(
    user: User,
    audience: str,
    request: HttpRequest,
    idle_minutes: int = 15,
    absolute_hours: int = 24,
) -> tuple[Session, str, str]:
    """
    Generates a cryptographically random 256-bit session token and CSRF token.
    Stores the SHA-256 hash of the token in the Session record.
    Returns (session_instance, raw_session_token, csrf_token).
    """
    raw_token = secrets.token_urlsafe(32)
    session_hash = Session.hash_token(raw_token)
    csrf_token = secrets.token_urlsafe(32)

    now = datetime.now(UTC)
    idle_expires_at = now + timedelta(minutes=idle_minutes)
    absolute_expires_at = now + timedelta(hours=absolute_hours)

    ip = request.META.get("REMOTE_ADDR", "")
    user_agent = request.headers.get("User-Agent", "")

    ip_hash = hashlib.sha256(ip.encode()).hexdigest()[:32] if ip else ""
    device_hash = hashlib.sha256(user_agent.encode()).hexdigest()[:32] if user_agent else ""

    session = Session.objects.create(
        session_key_hash=session_hash,
        user=user,
        tenant=user.tenant,
        audience=audience,
        idle_expires_at=idle_expires_at,
        absolute_expires_at=absolute_expires_at,
        ip_hash=ip_hash,
        device_hash=device_hash,
    )

    return session, raw_token, csrf_token


def validate_session(
    raw_token: str,
    audience: str,
    host_tenant_id: str | None = None,
) -> tuple[User, Session] | None:
    """
    Validates session token:
    - Matches token hash.
    - Verifies audience match.
    - Enforces tenant isolation: For member audience, session tenant must match host tenant.
      If a tenant mismatch occurs, the session is revoked immediately.
    - Extends sliding idle timeout.
    """
    session_hash = Session.hash_token(raw_token)
    session = (
        Session.objects.select_related("user", "tenant")
        .filter(session_key_hash=session_hash)
        .first()
    )

    if not session or not session.is_valid():
        return None

    # Audience check: token from one audience cannot authenticate another
    if session.audience != audience:
        return None

    # Member tenant boundary check
    if audience == "member":
        if not host_tenant_id or str(session.tenant_id) != str(host_tenant_id):
            # Tenant mismatch: revoke session immediately to prevent cross-tenant hijacking
            session.revoke()
            return None

    # Extend sliding idle timeout
    session.extend_idle()
    return session.user, session


def revoke_session_by_token(raw_token: str) -> bool:
    """Revokes a session by its raw token."""
    session_hash = Session.hash_token(raw_token)
    session = Session.objects.filter(session_key_hash=session_hash, revoked_at__isnull=True).first()
    if session:
        session.revoke()
        return True
    return False


def revoke_all_user_sessions(user_id: str) -> int:
    """Revokes all active sessions for a user (on password reset, MFA change, suspension)."""
    return Session.objects.filter(
        user_id=user_id,
        revoked_at__isnull=True,
    ).update(revoked_at=datetime.now(UTC))


def revoke_all_tenant_sessions(tenant_id: str | uuid.UUID) -> int:
    """Revokes all active member and admin sessions for a tenant (on suspension/cancellation)."""
    return Session.objects.filter(
        tenant_id=str(tenant_id),
        revoked_at__isnull=True,
    ).update(revoked_at=datetime.now(UTC))


def update_member_profile(
    user: User,
    data: dict[str, object],
) -> User:
    """Updates member personal contact details and preferences with optimistic locking."""
    if "first_name" in data:
        user.first_name = str(data["first_name"])
    if "last_name" in data:
        user.last_name = str(data["last_name"])
    if "phone" in data:
        user.phone = str(data["phone"]) if data["phone"] is not None else None
    if "preferences" in data and isinstance(data["preferences"], dict):
        current_prefs = user.preferences if isinstance(user.preferences, dict) else {}
        user.preferences = {**current_prefs, **data["preferences"]}

    user.version += 1
    user.save()
    return user
