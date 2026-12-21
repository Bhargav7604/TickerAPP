import os
import warnings

from django.core.cache import CacheKeyWarning

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-insecure-secret-key")

INSTALLED_APPS = [
    "admin_interface",
    "colorfield",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "backend",
    "frontend"
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "backend.error_alerts.ErrorAlertMiddleware",   # C10: server errors reach the developer
]

ROOT_URLCONF = "webapp.urls"

WSGI_APPLICATION = "webapp.wsgi.application"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Live data the market-feed worker and every web worker share. Production sets REDIS_URL; without it (tests, local
# runs) each process keeps its own in-memory cache, which is enough for a single process.
REDIS_URL = os.environ.get("REDIS_URL", "")
if REDIS_URL:
    CACHES = {"default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
        "KEY_PREFIX": "tickerapp",
        "TIMEOUT": 300,
        "OPTIONS": {"socket_connect_timeout": 1, "socket_timeout": 2},
    }}
else:
    CACHES = {"default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "tickerapp",
        "OPTIONS": {"MAX_ENTRIES": 20000},
    }}

# B1 follow-up: price-store keys hold instrument names with spaces ("NSE:NIFTY 50"). Redis and the local cache accept them;
# the warning only concerns memcached, and it filled the worker log once a second.
warnings.simplefilter("ignore", CacheKeyWarning)

TEST_RUNNER = "webapp.test_runner.TestRunner"

X_FRAME_OPTIONS = "SAMEORIGIN"
SILENCED_SYSTEM_CHECKS = ["security.W019"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

STATIC_URL = "/static/"

TIME_ZONE = "UTC"
# Datetimes are stored as plain India (IST) clock times. Django 5 changed this default to True, so pin it.
USE_TZ = False

DATA_UPLOAD_MAX_NUMBER_FIELDS = 5000


# The public website's address, used for canonical links, the sitemap and links in emails (21 Dec 2026).
SITE_URL = os.environ.get("SAMATRYX_SITE_URL", "https://ticker.vlacksolutions.com").rstrip("/")
