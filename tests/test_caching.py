from django.test import TestCase, override_settings
from django.urls import reverse

from ithibati.models import RecoveryCode
from ithibati.testing import SoftAuthenticator, sign_in_confirmed
from tests.accounts import account
from tests.test_registration import ORIGIN, RP_ID, invitation, post_json


class SecretsAreNotStoredTest(TestCase):
    """Answers with recovery codes or an invitation link stay out of every cache."""

    def assert_not_stored(self, response, secret):
        self.assertContains(response, secret)
        self.assertIn("no-store", response["Cache-Control"])

    def test_new_recovery_codes(self):
        sign_in_confirmed(self.client, account())
        response = self.client.post(reverse("ithibati:recovery_codes"))
        self.assert_not_stored(response, response.context["recovery_codes"][0])

    @override_settings(ITHIBATI={"ORIGIN": ORIGIN, "RECOVERY_CODES": 1})
    def test_the_refill_after_the_last_code(self):
        for page in ("ithibati:recover", "ithibati:confirm"):
            with self.subTest(page=page):
                user = account()
                self.client.force_login(user)
                [last] = RecoveryCode.replace_for(user)
                response = self.client.post(reverse(page), {"code": last})
                self.assert_not_stored(response, response.context["recovery_codes"][0])

    def test_an_invitation_link(self):
        self.client.force_login(account())
        response = self.client.post(reverse("ithibati:invitations"), {"note": "For Ada"})
        self.assert_not_stored(response, "/invite/#")

    def test_the_answer_to_a_registration(self):
        invitation()
        options = post_json(
            self.client, "ithibati:registration_options", {"token": "token-1", "username": "ada"}
        ).json()
        credential = SoftAuthenticator(RP_ID, ORIGIN).create(options)
        response = post_json(self.client, "ithibati:registration", {"credential": credential})

        self.assert_not_stored(response, response.json()["recovery_codes"][0])
