"""System checks for the app's settings."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.checks import Error
from django.db import connections, router
from django.db.migrations.executor import MigrationExecutor
from django.db.models import Q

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


def check_identifiers(app_configs, databases=None, **kwargs) -> list[Error]:
    """Accounts without an identifier mean USERNAME_FIELD changed after they were created."""

    if not databases:
        return []

    user_model = get_user_model()
    field = conf.username_field()
    empty = Q(**{f"{field}__isnull": True}) | Q(**{field: ""})

    # migrate runs the checks first; a pending migration may create the column or fill it.
    # A router may keep the accounts out of a database, which then has no table to query.
    ready = [
        alias
        for alias in databases
        if router.allow_migrate_model(alias, user_model) and not _pending(alias)
    ]
    if not any(user_model.objects.using(alias).filter(empty).exists() for alias in ready):
        return []

    return [
        Error(
            f"Some accounts have no {field}, so they cannot sign in or be named.",
            hint="USERNAME_FIELD changed after accounts existed. Choose the mode before the "
            "first account and keep it.",
            id="ithibati.E002",
        )
    ]


def _pending(alias: str) -> bool:
    """Whether the database `alias` has migrations to apply."""

    executor = MigrationExecutor(connections[alias])
    return bool(executor.migration_plan(executor.loader.graph.leaf_nodes()))
