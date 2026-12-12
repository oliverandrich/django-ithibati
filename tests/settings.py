import os
from pathlib import Path
from typing import Any

import django

BASE_DIR = Path(__file__).resolve().parent

DEBUG = False
SECRET_KEY = "NOTASECRET"
ALLOWED_HOSTS = ["*"]
USE_TZ = True
USE_I18N = True
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("de", "German")]

INSTALLED_APPS = [
    "ithibati.apps.AdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "ithibati",
    "tests.testapp",
]

MIDDLEWARE = [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "tests.urls"
STATIC_URL = "/static/"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# SQLite by default; DATABASE=postgres runs the suite against PostgreSQL.
# Empty values make psycopg use the local Unix socket as the current user.
DATABASES: dict[str, dict[str, Any]] = {
    "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
}
if os.environ.get("DATABASE") == "postgres":
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "django_ithibati"),
        "USER": os.environ.get("POSTGRES_USER", ""),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
        "HOST": os.environ.get("POSTGRES_HOST", ""),
        "PORT": os.environ.get("POSTGRES_PORT", ""),
    }

AUTH_USER_MODEL = "testapp.User"
BAKER_CUSTOM_FIELDS_GEN = {"ithibati.fields.IdentifierField": "ithibati.testing.identifier"}
AUTHENTICATION_BACKENDS = ["ithibati.backends.PasskeyBackend"]
# Fast hashing; every password is unusable anyway.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

ITHIBATI = {
    "ORIGIN": "https://testserver",
    "RP_NAME": "Test",
}
LOGIN_URL = "ithibati:login"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "ithibati:login"

# Django 6.1 warns about sending without MAILERS; earlier versions know only EMAIL_BACKEND.
if django.VERSION >= (6, 1):
    MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}
