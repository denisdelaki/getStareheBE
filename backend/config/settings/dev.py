"""Development settings for getStarehe backend."""

import os
import secrets

from .base import *  # noqa: F403

DEBUG = True

# In local dev, generate an ephemeral secret if SECRET_KEY is not provided in .env
SECRET_KEY = env("SECRET_KEY") or f"django-insecure-dev-{secrets.token_urlsafe(48)}"  # noqa: F405

ALLOWED_HOSTS = ["*"]

# In dev, allow CORS for Angular apps
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# In dev over plain HTTP (127.0.0.1 / localhost), allow XSRF-TOKEN without HTTPS
CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=False)  # noqa: F405
PLATFORM_HOSTS_ALLOWLIST = env.list(  # noqa: F405
    "PLATFORM_HOSTS_ALLOWLIST",
    default=[
        "platform.getstarehe.com",
        "getstarehebe.onrender.com",
        "starehe-platform-admin.vercel.app",
        "localhost",
        "127.0.0.1",
    ],
)
for _platform_host in ("getstarehebe.onrender.com", "starehe-platform-admin.vercel.app"):
    if _platform_host not in PLATFORM_HOSTS_ALLOWLIST:
        PLATFORM_HOSTS_ALLOWLIST.append(_platform_host)

# Development tenant URL routing via /t/<tenantId> across public (4200), member (4201), admin (4202)
TENANT_ID_ROUTING_ENABLED = env.bool("TENANT_ID_ROUTING_ENABLED", default=True)  # noqa: F405
TENANT_PATH_PREFIX = env("TENANT_PATH_PREFIX", default="/t")  # noqa: F405
SHARED_TENANT_HOSTS = env.list(  # noqa: F405
    "SHARED_TENANT_HOSTS",
    default=[
        "localhost",
        "127.0.0.1",
        "getstarehebe.onrender.com",
        "starehe-public-site.vercel.app",
        "starehe-member-portal-zeta.vercel.app",
        "starehe-admin-dashboard.vercel.app",
    ],
)
for _shared_host in (
    "getstarehebe.onrender.com",
    "starehe-public-site.vercel.app",
    "starehe-member-portal-zeta.vercel.app",
    "starehe-admin-dashboard.vercel.app",
):
    if _shared_host not in SHARED_TENANT_HOSTS:
        SHARED_TENANT_HOSTS.append(_shared_host)
TENANT_DEV_PUBLIC_BASE_URL = env("TENANT_DEV_PUBLIC_BASE_URL", default="http://localhost:4200")  # noqa: F405
TENANT_DEV_MEMBER_BASE_URL = env("TENANT_DEV_MEMBER_BASE_URL", default="http://localhost:4201")  # noqa: F405
TENANT_DEV_ADMIN_BASE_URL = env("TENANT_DEV_ADMIN_BASE_URL", default="http://localhost:4202")  # noqa: F405
TENANT_DEV_DOMAIN_ENABLED = env.bool("TENANT_DEV_DOMAIN_ENABLED", default=True)  # noqa: F405
TENANT_DEV_BASE_DOMAIN = env("TENANT_DEV_BASE_DOMAIN", default="localhost")  # noqa: F405
TENANT_DEV_PORT = env.int("TENANT_DEV_PORT", default=4200)  # noqa: F405
TENANT_DEV_SCHEME = env("TENANT_DEV_SCHEME", default="http")  # noqa: F405
ALLOW_DEV_ORIGIN_TENANT_FALLBACK = env.bool("ALLOW_DEV_ORIGIN_TENANT_FALLBACK", default=True)  # noqa: F405

# SQLite fallback for local testing/seeding without active postgres container
if (
    env.bool("USE_SQLITE", default=False)  # noqa: F405
    or not env("DATABASE_URL", default="")  # noqa: F405
    or env("DATABASE_URL", default="").startswith("sqlite")  # noqa: F405
):
    DATABASES = {  # noqa: F405
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "dev_db.sqlite3",  # noqa: F405
            "ATOMIC_REQUESTS": True,
            "OPTIONS": {
                "timeout": 30,
                "transaction_mode": "IMMEDIATE",
                "init_command": (
                    "PRAGMA journal_mode=WAL;PRAGMA synchronous=NORMAL;PRAGMA busy_timeout=30000;"
                ),
            },
        }
    }
    CACHES = {  # noqa: F405
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }

if not os.environ.get("REDIS_URL", "").strip():
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
