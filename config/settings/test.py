from .base import *

DEBUG = False
SECRET_KEY = "test-secret-key"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
PLATFORM_ENABLE_SCHEDULER = False

# Pytest uses the SQLite backend so test runs stay self-contained and do not
# depend on an external PostgreSQL server from the base/local settings modules.
# pytest-django may replace NAME with its own temporary test database value.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "test.sqlite3",
    }
}
