"""Development settings for getStarehe backend."""

from .base import *  # noqa: F403

DEBUG = True

ALLOWED_HOSTS = ["*"]

# In dev, allow CORS for Angular apps
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# SQLite fallback for local testing/seeding without active postgres container
if env.bool("USE_SQLITE", default=False) or env("DATABASE_URL", default="").startswith("sqlite"):  # noqa: F405
    DATABASES = {  # noqa: F405
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "dev_db.sqlite3",  # noqa: F405
            "ATOMIC_REQUESTS": True,
        }
    }
    CACHES = {  # noqa: F405
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
