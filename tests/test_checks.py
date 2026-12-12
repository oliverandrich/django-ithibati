from django.conf import settings
from django.test import SimpleTestCase

from ithibati.checks import check_mail


class MailCheckTest(SimpleTestCase):
    SMTP = "django.core.mail.backends.smtp.EmailBackend"

    def errors(
        self, identifier="email", backend=SMTP, sender="accounts@example.org", *, debug=False
    ):
        with self.settings(
            ITHIBATI={**settings.ITHIBATI, "IDENTIFIER": identifier},
            MAILERS={"default": {"BACKEND": backend}},
            DEFAULT_FROM_EMAIL=sender,
            DEBUG=debug,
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
        with self.settings(
            ITHIBATI={**settings.ITHIBATI, "IDENTIFIER": "email"},
            MAILERS={"default": {"OPTIONS": {"host": "mail.example.org"}}},
            DEFAULT_FROM_EMAIL="accounts@example.org",
            DEBUG=False,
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
                self.settings(
                    ITHIBATI={**settings.ITHIBATI, "IDENTIFIER": "email"},
                    EMAIL_BACKEND=backend,
                    DEFAULT_FROM_EMAIL="accounts@example.org",
                    DEBUG=False,
                ),
            ):
                if hasattr(settings, "MAILERS"):
                    del settings.MAILERS
                self.assertEqual([error.id for error in check_mail(None)], errors)
