"""System checks for the app's settings."""

from django.conf import settings
from django.core.checks import Error

from ithibati import conf

# Backends that keep a mail on this machine, so no invitee receives it.
LOCAL_BACKENDS = {
    "django.core.mail.backends.console.EmailBackend",
    "django.core.mail.backends.dummy.EmailBackend",
    "django.core.mail.backends.filebased.EmailBackend",
    "django.core.mail.backends.locmem.EmailBackend",
}
# Django's mailer for send_mail() without `using`; the stubs lack django.core.mail.handler.
DEFAULT_MAILER = "default"
# Django's backend for a mailer that names none.
SMTP = "django.core.mail.backends.smtp.EmailBackend"


def _default_backend() -> str:
    """The backend of send_mail() without `using`, as Django picks it."""
    # Django 6.1 takes MAILERS once a project sets it, else EMAIL_BACKEND, like earlier versions.
    if hasattr(settings, "MAILERS"):
        return settings.MAILERS.get(DEFAULT_MAILER, {}).get("BACKEND", SMTP)
    return settings.EMAIL_BACKEND


def check_mail(app_configs, **kwargs) -> list[Error]:
    """Addressed accounts join through a mailed link, so mail must leave the machine."""
    if settings.DEBUG or conf.identifier() != "email":
        return []
    if _default_backend() in LOCAL_BACKENDS or settings.DEFAULT_FROM_EMAIL == "webmaster@localhost":
        return [
            Error(
                "Addressed accounts need a mail server and a sender, or nobody can join.",
                hint="Point MAILERS at a mail server and DEFAULT_FROM_EMAIL at its sender.",
                id="ithibati.E001",
            )
        ]
    return []
