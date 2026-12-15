"""Production settings for getStarehe backend."""

from .base import *  # noqa: F403

DEBUG = False

# Strict production security flags
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
TENANT_ID_ROUTING_ENABLED = False
TENANT_DEV_DOMAIN_ENABLED = False
ALLOW_DEV_ORIGIN_TENANT_FALLBACK = False
SHARED_TENANT_HOSTS = []
PLATFORM_HOSTS_ALLOWLIST = env.list(  # noqa: F405
    "PLATFORM_HOSTS_ALLOWLIST",
    default=["platform.getstarehe.com"],
)

# Disable Django Admin in production to avoid tenant bypass
ADMIN_ENABLED = False

# API docs exposure: staff-only or disabled in production
ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=False)  # noqa: F405
