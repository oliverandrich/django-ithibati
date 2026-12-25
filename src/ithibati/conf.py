"""Settings of the app, read from the project's ITHIBATI dict.

ORIGIN is required. Every other key has a default.
"""

from datetime import timedelta
from typing import Any, cast
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.db import models

DEFAULTS: dict[str, Any] = {
    # The public origin, such as https://example.com. Passkeys are bound to its host.
    "ORIGIN": None,
    # Shown by the browser while it creates a passkey.
    "RP_NAME": "",
    "INVITATION_DAYS": 7,
    # How many invitations one account may create in 24 hours.
    "INVITATIONS_PER_DAY": 20,
    # How many address changes one account may ask for in 24 hours; each mails a typed address.
    "ADDRESS_REQUESTS_PER_DAY": 5,
    # How long a passkey confirmation unlocks sensitive actions.
    "CONFIRMATION_SECONDS": 300,
    "RECOVERY_CODES": 12,
    # How long a WebAuthn challenge stays valid.
    "CHALLENGE_SECONDS": 300,
    # The template that every ithibati page extends.
    "BASE_TEMPLATE": "base.html",
}


def _get(name: str) -> Any:
    project = getattr(settings, "ITHIBATI", {})
    unknown = set(project) - set(DEFAULTS)
    if unknown:
        raise ImproperlyConfigured(f"ITHIBATI has unknown keys: {', '.join(sorted(unknown))}.")
    return project.get(name, DEFAULTS[name])


def origin() -> str:
    value = _get("ORIGIN")
    if not value:
        raise ImproperlyConfigured('ITHIBATI["ORIGIN"] must name the public origin.')
    return value.rstrip("/")


def rp_id() -> str:
    return urlsplit(origin()).hostname or ""


def rp_name() -> str:
    return _get("RP_NAME")


def invitation_lifetime() -> timedelta:
    return timedelta(days=_get("INVITATION_DAYS"))


def invitations_per_day() -> int:
    return _get("INVITATIONS_PER_DAY")


def address_requests_per_day() -> int:
    return _get("ADDRESS_REQUESTS_PER_DAY")


def confirmation_window() -> timedelta:
    return timedelta(seconds=_get("CONFIRMATION_SECONDS"))


def recovery_code_count() -> int:
    return _get("RECOVERY_CODES")


def challenge_lifetime() -> timedelta:
    return timedelta(seconds=_get("CHALLENGE_SECONDS"))


def base_template() -> str:
    return _get("BASE_TEMPLATE")


def username_field() -> str:
    """The name of the user model's identifying field, its USERNAME_FIELD."""

    # Django leaves USERNAME_FIELD to the subclass, so django-stubs omits it on AbstractBaseUser.
    return cast(str, get_user_model().USERNAME_FIELD)  # ty: ignore[invalid-attribute-access]


def identifier() -> str:
    """ "email" when the user model's USERNAME_FIELD is an EmailField, else "username".

    The model decides, so no setting can contradict it.
    """

    field = get_user_model()._meta.get_field(username_field())
    return "email" if isinstance(field, models.EmailField) else "username"
