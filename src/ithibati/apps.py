"""The app config, and AdminConfig, which makes ithibati's admin site the default."""

from django.apps import AppConfig
from django.contrib.admin import apps as admin_apps
from django.core import checks


class IthibatiConfig(AppConfig):
    default = True
    name = "ithibati"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from ithibati.checks import check_identifiers, check_mail  # noqa: PLC0415

        # A deploy check, like Django's mail.E001: a test run's locmem backend is no mistake.
        checks.register(check_mail, deploy=True)
        # Tagged database: Django passes the databases to commands that use them, such as migrate.
        checks.register(check_identifiers, checks.Tags.database)


class AdminConfig(admin_apps.AdminConfig):
    """Lists in INSTALLED_APPS in place of django.contrib.admin, so admin.site is ithibati's."""

    # Inherited True would make it a second default config of the ithibati package.
    default = False
    default_site = "ithibati.admin.AdminSite"
