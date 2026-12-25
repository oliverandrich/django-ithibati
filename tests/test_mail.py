from datetime import timedelta

from django.conf import settings
from django.core import mail as outbox
from django.test import SimpleTestCase
from django.utils import timezone

from ithibati import mail


class Expiring:
    expires_at = timezone.now() + timedelta(days=7)


# Each mail with the context its caller passes.
MAILS = {
    "invitation": {"link": "https://testserver/invite/#t", "invitation": Expiring()},
    "address_link": {"link": "https://testserver/account/address/confirm/#t", "address": "a@b.c"},
    "address_notice": {"address": "a@b.c"},
}


class FrameTest(SimpleTestCase):
    def send_all(self) -> list[str]:
        for name, context in MAILS.items():
            self.assertTrue(mail.send(name, "ada@example.org", context), name)
        return [str(message.alternatives[0][0]) for message in outbox.outbox]  # ty: ignore[missing-attribute]

    def test_every_html_mail_has_the_frame_with_the_site_name(self):
        for html in self.send_all():
            self.assertIn("<!doctype html>", html)
            self.assertIn('<meta charset="utf-8">', html)
            self.assertIn("Test", html)

    def test_a_project_replaces_the_frame_of_every_mail_at_once(self):
        frame = settings.BASE_DIR / "frame_templates"
        with self.settings(
            TEMPLATES=[{**settings.TEMPLATES[0], "DIRS": [frame, *settings.TEMPLATES[0]["DIRS"]]}]
        ):
            htmls = self.send_all()

        self.assertEqual(len(htmls), len(MAILS))
        for html in htmls:
            self.assertIn("The project's frame", html)
