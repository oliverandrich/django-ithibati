"""Settings of the demo project. Not for production: DEBUG, a fixed key and the console mailer."""

import os
from pathlib import Path

import django

BASE_DIR = Path(__file__).resolve().parent.parent
PORT = os.environ.get("DEMO_PORT", "8000")

DEBUG = True
SECRET_KEY = "demo-only-not-secret"
# Only localhost: passkeys are bound to ORIGIN's host, so 127.0.0.1 would fail.
ALLOWED_HOSTS = ["localhost"]
USE_TZ = True
USE_I18N = True
LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("de", "Deutsch")]

INSTALLED_APPS = [
    "ithibati.apps.AdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "demo",
    "ithibati",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "demo.urls"
STATIC_URL = "/static/"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "demo.context_processors.demo",
            ],
        },
    },
]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_USER_MODEL = "demo.User"
AUTHENTICATION_BACKENDS = ["ithibati.backends.PasskeyBackend"]

ITHIBATI = {
    # Passkeys are bound to this host. localhost is a secure context without TLS.
    "ORIGIN": f"http://localhost:{PORT}",
    "RP_NAME": "ithibati demo",
}
# DEMO_IDENTIFIER=email names accounts by their address: mailed invitations and address
# changes. demo.User reads it at setup; a database keeps the mode it started with.
DEMO_IDENTIFIER = os.environ.get("DEMO_IDENTIFIER", "username")
LOGIN_URL = "ithibati:login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"

# Mails appear in the terminal that runs the server. Django 6.1 reads MAILERS.
CONSOLE = "django.core.mail.backends.console.EmailBackend"
if django.VERSION >= (6, 1):
    MAILERS = {"default": {"BACKEND": CONSOLE}}
else:
    EMAIL_BACKEND = CONSOLE
DEFAULT_FROM_EMAIL = "demo@localhost"
