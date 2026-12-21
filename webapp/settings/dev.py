import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DEBUG = True

# Local trial runs only (never production, which does not load this file): with SAMATRYX_PRINT_EMAILS=1 and no email
# server set up, sign-up and password codes are written to the server log instead of being emailed.
PRINT_EMAILS_TO_CONSOLE = os.environ.get("SAMATRYX_PRINT_EMAILS") == "1"

ALLOWED_HOSTS = []

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            Path.joinpath(BASE_DIR, "templates"),
            Path.joinpath(BASE_DIR, "frontend", "gui", "build"),
        ],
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

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path.joinpath(BASE_DIR, "db.sqlite3"),
    }
}

STATIC_URL = "/static/"

STATICFILES_DIRS = [
    Path.joinpath(BASE_DIR, "frontend", "gui", "build", "static"),
    Path.joinpath(BASE_DIR, "frontend", "gui", "build"),
]

CORS_ORIGIN_WHITELIST = [
    "http://localhost:3000"
]
