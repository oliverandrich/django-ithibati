from contextlib import nullcontext
from unittest import mock

from django.conf import settings
from django.core.checks.registry import registry
from django.test import SimpleTestCase, TestCase

from ithibati import checks
from ithibati.checks import check_identifiers, check_mail
from tests.accounts import account, addressed


class MailCheckTest(SimpleTestCase):
    SMTP = "django.core.mail.backends.smtp.EmailBackend"

    def test_it_is_a_deploy_check(self):
        # Like Django's mail.E001: a test run's locmem backend must not stop the suite.
        self.assertNotIn(check_mail, registry.get_checks(include_deployment_checks=False))
        self.assertIn(check_mail, registry.get_checks(include_deployment_checks=True))

    def errors(
        self, identifier="email", backend=SMTP, sender="accounts@example.org", *, debug=False
    ):
        with (
            addressed() if identifier == "email" else nullcontext(),
            self.settings(
                MAILERS={"default": {"BACKEND": backend}},
                DEFAULT_FROM_EMAIL=sender,
                DEBUG=debug,
            ),
        ):
            return [error.id for error in check_mail(None)]

    def test_addressed_accounts_need_a_mail_server_and_a_sender(self):
        self.assertEqual(self.errors(), [])
        self.assertEqual(
            self.errors(backend="django.core.mail.backends.console.EmailBackend"),
            ["ithibati.E001"],
        )
        self.assertEqual(self.errors(sender="webmaster@localhost"), ["ithibati.E001"])

    def test_a_mailer_without_a_backend_sends_through_smtp(self):
        with (
            addressed(),
            self.settings(
                MAILERS={"default": {"OPTIONS": {"host": "mail.example.org"}}},
                DEFAULT_FROM_EMAIL="accounts@example.org",
                DEBUG=False,
            ),
        ):
            self.assertEqual(check_mail(None), [])

    def test_named_accounts_and_debug_need_none(self):
        console = "django.core.mail.backends.console.EmailBackend"
        self.assertEqual(self.errors(identifier="username", backend=console), [])
        self.assertEqual(self.errors(backend=console, debug=True), [])

    def test_without_mailers_the_email_backend_counts(self):
        # Django before 6.1 knows no MAILERS, and 6.1 still takes EMAIL_BACKEND without them.
        console = "django.core.mail.backends.console.EmailBackend"
        for backend, errors in ((console, ["ithibati.E001"]), (self.SMTP, [])):
            with (
                self.subTest(backend=backend),
                addressed(),
                self.settings(
                    EMAIL_BACKEND=backend,
                    DEFAULT_FROM_EMAIL="accounts@example.org",
                    DEBUG=False,
                ),
            ):
                if hasattr(settings, "MAILERS"):
                    del settings.MAILERS
                self.assertEqual([error.id for error in check_mail(None)], errors)


class NoUserTable:
    """A router that keeps the user model out of every database."""

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return False if (app_label, model_name) == ("testapp", "user") else None


class IdentifierCheckTest(TestCase):
    def errors(self) -> list[str | None]:
        return [error.id for error in check_identifiers(None, databases=["default"])]

    def test_accounts_with_an_identifier_pass(self):
        account()
        self.assertEqual(self.errors(), [])

    def test_an_account_without_an_identifier_means_the_mode_changed(self):
        account(username="ada")
        with addressed():
            self.assertEqual(self.errors(), ["ithibati.E002"])

    def test_without_a_database_the_check_does_not_run(self):
        # Django passes databases only to commands that use them, such as migrate.
        account(username="ada")
        with addressed():
            self.assertEqual(check_identifiers(None), [])

    def test_a_database_without_the_user_table_is_not_queried(self):
        account(username="ada")
        with (
            addressed(),
            self.settings(DATABASE_ROUTERS=[NoUserTable()]),
            self.assertNumQueries(0),
        ):
            self.assertEqual(self.errors(), [])

    def test_while_migrations_are_pending_the_check_waits(self):
        # A pending migration may add the column or fill it, and migrate runs the check first.
        account(username="ada")
        with addressed(), mock.patch.object(checks, "_pending", return_value=True):
            self.assertEqual(self.errors(), [])
