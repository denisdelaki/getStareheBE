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

# Disable Django Admin in production to avoid tenant bypass
ADMIN_ENABLED = False

# API docs exposure: staff-only or disabled in production
ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=False)  # noqa: F405
