"""Testing settings for getStarehe backend."""

from pathlib import Path

from .base import *  # noqa: F403

DEBUG = False
TESTING = True

# Ensure STATIC_ROOT exists during test runs so WhiteNoise does not emit missing-directory warnings.
Path(STATIC_ROOT).mkdir(parents=True, exist_ok=True)  # noqa: F405

SECRET_KEY = "test-secret-key-for-starehe-pytest-suite-satisfying-security-minimums"  # noqa: S105

# Fast password hashing for tests
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Use in-memory cache for tests
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}

# Synchronous Celery in tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Fast SQLite or test Postgres DB
if env("USE_SQLITE", default=False):  # noqa: F405
    DATABASES = {  # noqa: F405
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
            "ATOMIC_REQUESTS": True,
        }
    }
