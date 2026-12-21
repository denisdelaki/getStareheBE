"""Base settings for getStarehe backend."""

from pathlib import Path

import environ
from corsheaders.defaults import default_headers

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    SECRET_KEY=(str, ""),
    DATABASE_URL=(str, ""),
    REDIS_URL=(str, "redis://localhost:6379/0"),
    CELERY_BROKER_URL=(str, "redis://localhost:6379/1"),
    ALLOWED_HOSTS=(list, ["*"]),
    PLATFORM_HOSTS_ALLOWLIST=(
        list,
        [
            "platform.getstarehe.com",
            "getstarehebe.onrender.com",
            "starehe-platform-admin.vercel.app",
            "localhost",
            "127.0.0.1",
        ],
    ),
    CORS_ALLOWED_ORIGINS=(list, []),
    CSRF_COOKIE_SECURE=(bool, True),
    TENANT_BASE_DOMAIN=(str, "getstarehe.com"),
    TENANT_ID_ROUTING_ENABLED=(bool, False),
    TENANT_PATH_PREFIX=(str, "/t"),
    SHARED_TENANT_HOSTS=(list, []),
    TENANT_DEV_PUBLIC_BASE_URL=(str, "http://localhost:4200"),
    TENANT_DEV_MEMBER_BASE_URL=(str, "http://localhost:4201"),
    TENANT_DEV_ADMIN_BASE_URL=(str, "http://localhost:4202"),
    TENANT_DEV_DOMAIN_ENABLED=(bool, False),
    TENANT_DEV_BASE_DOMAIN=(str, "localhost"),
    TENANT_DEV_PORT=(int, 4200),
    TENANT_DEV_SCHEME=(str, "http"),
    STATIC_ROOT=(str, str(BASE_DIR / "staticfiles")),
    STATIC_URL=(str, "/static/"),
    MEDIA_ROOT=(str, str(BASE_DIR / "media")),
    MEDIA_URL=(str, "/media/"),
    AWS_STORAGE_BUCKET_NAME=(str, "getstarehe-assets"),
    AWS_S3_ENDPOINT_URL=(str, "http://localhost:9000"),
    AWS_ACCESS_KEY_ID=(str, ""),
    AWS_SECRET_ACCESS_KEY=(str, ""),
    ENCRYPTION_MASTER_KEY=(str, ""),
    SENTRY_DSN=(str, ""),
    OTEL_EXPORTER_OTLP_ENDPOINT=(str, ""),
    ENABLE_API_DOCS=(bool, True),
    INTERNAL_PROBE_SECRET=(str, ""),
    GOOGLE_OAUTH_CLIENT_ID=(str, ""),
    GOOGLE_OAUTH_CLIENT_SECRET=(str, ""),
    APPLE_OAUTH_CLIENT_ID=(str, ""),
    APPLE_OAUTH_TEAM_ID=(str, ""),
    APPLE_OAUTH_KEY_ID=(str, ""),
    APPLE_OAUTH_PRIVATE_KEY=(str, ""),
)

# Read .env if present (support both repo root and backend/ directory)
for _env_file in (BASE_DIR.parent / ".env", BASE_DIR / ".env"):
    if _env_file.exists():
        environ.Env.read_env(_env_file)

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")
ENCRYPTION_MASTER_KEY = env("ENCRYPTION_MASTER_KEY")
ENABLE_API_DOCS = env("ENABLE_API_DOCS")
INTERNAL_PROBE_SECRET = env("INTERNAL_PROBE_SECRET")
GOOGLE_OAUTH_CLIENT_ID = env("GOOGLE_OAUTH_CLIENT_ID")
GOOGLE_OAUTH_CLIENT_SECRET = env("GOOGLE_OAUTH_CLIENT_SECRET")
APPLE_OAUTH_CLIENT_ID = env("APPLE_OAUTH_CLIENT_ID")
APPLE_OAUTH_TEAM_ID = env("APPLE_OAUTH_TEAM_ID")
APPLE_OAUTH_KEY_ID = env("APPLE_OAUTH_KEY_ID")
APPLE_OAUTH_PRIVATE_KEY = env("APPLE_OAUTH_PRIVATE_KEY")

INSTALLED_APPS = [
    # Core Django apps
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    "storages",
    # Internal core & foundation
    "core",
    "tenants",
    "identity",
    "api",
    # Domain app skeletons
    "catalog",
    "booking",
    "dining",
    "payments",
    "members",
    "crm",
    "support",
    "inventory",
    "staffing",
    "reports",
    "files",
    "onboarding",
    "concierge",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "core.logging.middleware.RequestTraceMiddleware",
    # Tenancy resolution runs right after tracing to bind tenant early
    "core.tenancy.middleware.TenantResolutionMiddleware",
    "core.csrf.middleware.DynamicTenantCsrfMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database Configuration with PgBouncer & RLS compatibility
if env("DATABASE_URL"):
    DATABASES = {
        "default": env.db("DATABASE_URL"),
    }
    DATABASES["default"]["ATOMIC_REQUESTS"] = True
    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
            "ATOMIC_REQUESTS": True,
        }
    }

# Password validation with Argon2id default
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Custom User Model
AUTH_USER_MODEL = "identity.User"

# Silenced system checks:
# - auth.E003: Email uniqueness is scoped per (tenant, audience, email) via
#   UniqueConstraint, not global unique=True
# - security.W003: CSRF protection is handled by DynamicTenantCsrfMiddleware
#   supporting dynamic tenant domains
SILENCED_SYSTEM_CHECKS = ["auth.E003", "security.W003"]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static & Media
STATIC_ROOT = env("STATIC_ROOT")
STATIC_URL = env("STATIC_URL")
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_ROOT = env("MEDIA_ROOT")
MEDIA_URL = env("MEDIA_URL")

# Five 10 MiB images, base64-encoded, plus room for service metadata.
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * (4 * ((10 * 1024 * 1024 + 2) // 3) + 32) + 256 * 1024

# Redis Cache
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL"),
    }
}

# Celery Configuration
CELERY_BROKER_URL = env("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = env("REDIS_URL")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"

# DRF Configuration
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "identity.authentication.MemberSessionAuthentication",
        "identity.authentication.AdminSessionAuthentication",
        "identity.authentication.PlatformSessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "EXCEPTION_HANDLER": "core.errors.handlers.custom_exception_handler",
    "UNAUTHENTICATED_USER": None,
}

# drf-spectacular: Explicitly emit OpenAPI 3.1.0
SPECTACULAR_SETTINGS = {
    "TITLE": "getStarehe Hospitality Platform API",
    "DESCRIPTION": "Multi-Tenant Hospitality Modular Monolith REST API",
    "VERSION": "1.0.0",
    "OAS_VERSION": "3.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "RoomStatusEnum": [
            "available",
            "occupied",
            "cleaning",
            "maintenance",
            "out_of_order",
        ],
        "ExperienceStatusEnum": "catalog.models.Experience.STATUS_CHOICES",
        "PaymentTransactionStatusEnum": "payments.models.PaymentTransaction.STATUS_CHOICES",
        "BookingStatusEnum": "booking.models.Booking.STATUS_CHOICES",
        "DiningTableStatusEnum": "dining.models.DiningTable.STATUS_CHOICES",
        "TableReservationStatusEnum": "dining.models.TableReservation.STATUS_CHOICES",
        "KitchenOrderStatusEnum": [
            "received",
            "preparing",
            "ready",
            "ready_for_pickup",
            "on_the_way",
            "dispatched",
            "served",
            "collected",
            "delivered",
            "completed",
            "cancelled",
        ],
    },
}

# Double-Submit CSRF Configuration (per D3)
CSRF_COOKIE_NAME = "XSRF-TOKEN"
CSRF_HEADER_NAME = "HTTP_X_XSRF_TOKEN"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_PATH = "/"
CSRF_COOKIE_SECURE = env("CSRF_COOKIE_SECURE")
PLATFORM_HOSTS_ALLOWLIST = env("PLATFORM_HOSTS_ALLOWLIST")
for _platform_host in ("getstarehebe.onrender.com", "starehe-platform-admin.vercel.app"):
    if _platform_host not in PLATFORM_HOSTS_ALLOWLIST:
        PLATFORM_HOSTS_ALLOWLIST.append(_platform_host)
TENANT_BASE_DOMAIN = env("TENANT_BASE_DOMAIN")
TENANT_ID_ROUTING_ENABLED = env("TENANT_ID_ROUTING_ENABLED")
TENANT_PATH_PREFIX = env("TENANT_PATH_PREFIX")
SHARED_TENANT_HOSTS = env("SHARED_TENANT_HOSTS")
TENANT_DEV_PUBLIC_BASE_URL = env("TENANT_DEV_PUBLIC_BASE_URL")
TENANT_DEV_MEMBER_BASE_URL = env("TENANT_DEV_MEMBER_BASE_URL")
TENANT_DEV_ADMIN_BASE_URL = env("TENANT_DEV_ADMIN_BASE_URL")
TENANT_DEV_DOMAIN_ENABLED = env("TENANT_DEV_DOMAIN_ENABLED")
TENANT_DEV_BASE_DOMAIN = env("TENANT_DEV_BASE_DOMAIN")
TENANT_DEV_PORT = env("TENANT_DEV_PORT")
TENANT_DEV_SCHEME = env("TENANT_DEV_SCHEME")
ALLOW_DEV_ORIGIN_TENANT_FALLBACK = False

# CORS headers required by Angular / SPA clients
CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    *default_headers,
    "x-xsrf-token",
    "if-match",
    "idempotency-key",
    "x-booking-token",
    "x-request-id",
    "x-tenant-id",
    "x-tenant-slug",
]
CORS_EXPOSE_HEADERS = [
    "etag",
    "location",
    "retry-after",
    "x-request-id",
]

# Sentry (disabled if DSN empty)
SENTRY_DSN = env("SENTRY_DSN")
if SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.redis import RedisIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration(), CeleryIntegration(), RedisIntegration()],
        traces_sample_rate=0.1,
        send_default_pii=False,
    )

# Structured JSON Logging
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": "core.logging.formatters.StructuredJsonFormatter",
        },
        "verbose": {
            "format": "{asctime} [{levelname}] {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "starehe": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
