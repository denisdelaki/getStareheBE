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
SESSION_COOKIE_DOMAIN = None
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_DOMAIN = None

_RENDER_VERCEL_HOSTS = [
    "getstarehebe.onrender.com",
    "starehe-public-site.vercel.app",
    "starehe-member-portal-zeta.vercel.app",
    "starehe-admin-dashboard.vercel.app",
    "starehe-platform-admin.vercel.app",
]

if "*" not in ALLOWED_HOSTS:  # noqa: F405
    for _host in _RENDER_VERCEL_HOSTS:
        if _host not in ALLOWED_HOSTS:  # noqa: F405
            ALLOWED_HOSTS.append(_host)  # noqa: F405

_RENDER_VERCEL_ORIGINS = [f"https://{_host}" for _host in _RENDER_VERCEL_HOSTS]

CSRF_TRUSTED_ORIGINS = env.list(  # noqa: F405
    "CSRF_TRUSTED_ORIGINS",
    default=list(_RENDER_VERCEL_ORIGINS),
)
for _origin in _RENDER_VERCEL_ORIGINS:
    if _origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(_origin)

CORS_ALLOWED_ORIGINS = env.list(  # noqa: F405
    "CORS_ALLOWED_ORIGINS",
    default=list(_RENDER_VERCEL_ORIGINS),
)
for _origin in _RENDER_VERCEL_ORIGINS:
    if _origin not in CORS_ALLOWED_ORIGINS:
        CORS_ALLOWED_ORIGINS.append(_origin)

CORS_ALLOW_CREDENTIALS = True

TENANT_ID_ROUTING_ENABLED = False
TENANT_DEV_DOMAIN_ENABLED = False
ALLOW_DEV_ORIGIN_TENANT_FALLBACK = False
SHARED_TENANT_HOSTS = []
PLATFORM_HOSTS_ALLOWLIST = env.list(  # noqa: F405
    "PLATFORM_HOSTS_ALLOWLIST",
    default=[
        "platform.getstarehe.com",
        "getstarehebe.onrender.com",
        "starehe-platform-admin.vercel.app",
    ],
)
for _platform_host in ("getstarehebe.onrender.com", "starehe-platform-admin.vercel.app"):
    if _platform_host not in PLATFORM_HOSTS_ALLOWLIST:
        PLATFORM_HOSTS_ALLOWLIST.append(_platform_host)

# Disable Django Admin in production to avoid tenant bypass
ADMIN_ENABLED = False

# API docs exposure: staff-only or disabled in production
ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=False)  # noqa: F405
