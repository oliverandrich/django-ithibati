import json
from datetime import timedelta
from unittest import mock

from django.contrib.auth import SESSION_KEY, user_logged_in
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.sessions.backends.base import UpdateError
from django.contrib.sessions.backends.db import SessionStore
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from model_bakery import baker

from ithibati.models import Invitation, Passkey, RecoveryCode, digest
from ithibati.signals import invitation_accepted
from ithibati.testing import SoftAuthenticator
from tests.accounts import account, addressed
from tests.testapp.models import User

RP_ID, ORIGIN = "testserver", "https://testserver"


def invitation(token="token-1", **fields) -> Invitation:
    fields.setdefault("expires_at", timezone.now() + timedelta(days=7))
    return baker.make(Invitation, token_hash=digest(token), **fields)


def post_json(client, name, body):
    return client.post(reverse(name), json.dumps(body), content_type="application/json")


class RegistrationTest(TestCase):
    def setUp(self):
        self.invitation = invitation()
        self.authenticator = SoftAuthenticator(RP_ID, ORIGIN)

    def post(self, name, body):
        return post_json(self.client, name, body)

    def options(self, token="token-1", username="ada"):
        return self.post("ithibati:registration_options", {"token": token, "username": username})

    def register(self, **options):
        created = self.authenticator.create(self.options(**options).json())
        return self.post("ithibati:registration", {"credential": created})

    def test_the_invitation_page_starts_a_registration(self):
        self.assertContains(self.client.get(reverse("ithibati:invite")), "data-passkey-register")

    def test_options_ask_for_a_discoverable_passkey(self):
        options = self.options().json()

        self.assertEqual(options["rp"]["id"], RP_ID)
        self.assertEqual(options["user"]["name"], "ada")
        self.assertEqual(options["authenticatorSelection"]["residentKey"], "required")
        self.assertEqual(options["authenticatorSelection"]["userVerification"], "preferred")
        self.assertEqual(options["attestation"], "none")
        # Without credProps the browser never reports whether the passkey is discoverable.
        self.assertEqual(options["extensions"], {"credProps": True})

    def test_an_unknown_expired_or_used_invitation_is_refused(self):
        invitation("expired", expires_at=timezone.now() - timedelta(seconds=1))
        invitation("used", accepted_at=timezone.now())

        for token in ("unknown", "expired", "used"):
            with self.subTest(token=token):
                response = self.options(token=token)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"], "invitation_unknown")

    def test_the_user_model_normalises_the_username(self):
        expected = User.normalize_username("  Ada ")
        self.assertEqual(self.options(username="  Ada ").json()["user"]["name"], expected)
        self.register(username="  Ada ")
        self.assertTrue(User.objects.filter(username=expected).exists())

    def test_spaces_around_a_bound_address_do_not_matter(self):
        # Django's own normalize_username() keeps them, unlike the test model's.
        keeps_spaces = mock.patch.object(
            User, "normalize_username", AbstractBaseUser.normalize_username
        )
        invitation("bound", identifier="ada@example.org")
        with addressed(), keeps_spaces:
            response = self.options(token="bound", username=" ada@example.org ")

        self.assertEqual(response.json()["user"]["name"], "ada@example.org")

    def test_a_taken_or_invalid_username_is_refused(self):
        account(username="taken")

        for username in ("taken", "", "no spaces"):
            with self.subTest(username=username):
                response = self.options(username=username)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["error"], "username_invalid")
                self.assertTrue(response.json()["messages"])

    def test_a_registration_creates_the_account_and_signs_it_in(self):
        response = self.register()
        self.assertEqual(response.status_code, 200)

        user = User.objects.get(username="ada")
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.is_staff)
        self.assertEqual(self.client.session[SESSION_KEY], str(user.pk))

        passkey = Passkey.objects.get(user=user)
        self.assertEqual(bytes(passkey.credential_id), self.authenticator.credential_id)
        self.assertEqual(bytes(passkey.user_handle), self.authenticator.user_handle)

        self.invitation.refresh_from_db()
        self.assertIsNotNone(self.invitation.accepted_at)

    def test_the_answer_carries_the_recovery_codes_once(self):
        codes = self.register().json()["recovery_codes"]
        self.assertEqual(len(codes), 12)
        stored = set(RecoveryCode.objects.values_list("code_hash", flat=True))
        self.assertEqual(stored, {digest(code) for code in codes})

    def test_an_admin_invitation_makes_an_administrator(self):
        self.invitation.grants_admin = True
        self.invitation.save()
        self.register()
        user = User.objects.get(username="ada")
        self.assertTrue(user.is_staff and user.is_superuser)

    def test_an_invitation_accepted_meanwhile_creates_nothing(self):
        created = self.authenticator.create(self.options().json())
        Invitation.objects.update(accepted_at=timezone.now())
        response = self.post("ithibati:registration", {"credential": created})
        self.assertEqual(response.json()["error"], "invitation_unknown")
        self.assertFalse(User.objects.filter(username="ada").exists())

    def on_acceptance(self, receiver):
        invitation_accepted.connect(receiver, weak=False, dispatch_uid="t")
        self.addCleanup(invitation_accepted.disconnect, dispatch_uid="t")

    def test_a_signal_names_the_account_and_its_invitation(self):
        received = []

        def receiver(sender, user, invitation, **kwargs):
            # A receiver may store rows for both, so they are saved by now.
            stored = Invitation.objects.get(pk=invitation.pk)
            received.append((User.objects.get(pk=user.pk), stored, stored.accepted_at is not None))

        self.on_acceptance(receiver)
        self.register()
        user = User.objects.get(username="ada")

        self.assertEqual(received, [(user, self.invitation, True)])

    def test_a_refused_registration_sends_no_signal(self):
        received = []
        self.on_acceptance(lambda sender, **kwargs: received.append(kwargs))
        created = self.authenticator.create(self.options().json())
        Invitation.objects.update(accepted_at=timezone.now())
        self.post("ithibati:registration", {"credential": created})

        self.assertEqual(received, [])

    def test_an_error_in_a_receiver_undoes_the_registration(self):
        # An IntegrityError too: the answer "username_invalid" would hide the receiver's fault.
        receiver = mock.Mock()
        self.on_acceptance(receiver)

        for error in (RuntimeError, IntegrityError):
            with self.subTest(error=error.__name__):
                receiver.side_effect = error
                with self.assertRaises(error):
                    self.register()

                self.assertFalse(User.objects.filter(username="ada").exists())
                self.assertNotIn(SESSION_KEY, self.client.session)

                self.invitation.refresh_from_db()
                self.assertIsNone(self.invitation.accepted_at)

    def test_a_challenge_is_spent_even_if_the_request_ends_in_an_error(self):
        # Django saves no session for a 500, which would leave the challenge open for a replay.
        receiver = mock.Mock(side_effect=RuntimeError)
        self.on_acceptance(receiver)
        credential = self.authenticator.create(self.options().json())
        with self.assertRaises(RuntimeError):
            self.post("ithibati:registration", {"credential": credential})

        receiver.side_effect = None
        response = self.post("ithibati:registration", {"credential": credential})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "passkey_refused")
        self.assertFalse(User.objects.filter(username="ada").exists())

    def test_a_session_deleted_meanwhile_registers_nobody(self):
        # Such as by signing out in another tab; the challenge cannot be marked as spent then.
        credential = self.authenticator.create(self.options().json())
        with mock.patch.object(SessionStore, "save", side_effect=UpdateError):
            response = self.post("ithibati:registration", {"credential": credential})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="ada").exists())

    def test_an_error_after_the_sign_in_keeps_the_account(self):
        # Only invitation_accepted belongs to the transaction, not the project's sign-in receivers.
        receiver = mock.Mock(side_effect=RuntimeError)
        user_logged_in.connect(receiver, weak=False, dispatch_uid="t")
        self.addCleanup(user_logged_in.disconnect, dispatch_uid="t")

        with self.assertRaises(RuntimeError):
            self.register()
        self.assertTrue(User.objects.filter(username="ada").exists())

    def test_a_passkey_without_a_resident_key_is_refused(self):
        created = self.authenticator.create(self.options().json())
        created["clientExtensionResults"] = {"credProps": {"rk": False}}
        response = self.post("ithibati:registration", {"credential": created})
        self.assertEqual(response.json()["error"], "passkey_refused")
        self.assertFalse(User.objects.filter(username="ada").exists())

    def test_a_browser_without_credprops_may_register(self):
        # No extension results say nothing about rk; only an explicit rk: false refuses.
        created = self.authenticator.create(self.options().json())
        created["clientExtensionResults"] = None
        response = self.post("ithibati:registration", {"credential": created})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username="ada").exists())

    def test_a_failed_verification_creates_nothing(self):
        options = self.options().json()
        self.authenticator.origin = "https://phishing.example"
        response = self.post(
            "ithibati:registration", {"credential": self.authenticator.create(options)}
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_a_malformed_credential_is_refused(self):
        for credential in ({}, {"response": "text"}, {"response": {"attestationObject": "AAAA"}}):
            with self.subTest(credential=credential):
                created = self.authenticator.create(self.options().json())
                sent = {**created, **credential} if credential else {}
                response = self.post("ithibati:registration", {"credential": sent})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {"error": "passkey_refused"})

        self.assertFalse(User.objects.exists())

    def test_a_registration_without_options_is_refused(self):
        created = self.authenticator.create({"challenge": "AAAA", "user": {"id": "AAAA"}})
        response = self.post("ithibati:registration", {"credential": created})
        self.assertEqual(response.status_code, 400)


class MalformedBodyTest(TestCase):
    def test_a_body_that_cannot_be_read_counts_as_empty(self):
        # Nested beyond Python's recursion limit, and half of a surrogate pair.
        for body in ("[" * 200_000, '{"token": "\\ud800"}', "no json"):
            with self.subTest(body=body[:20]):
                response = self.client.post(
                    reverse("ithibati:invitation_identifier"), body, content_type="application/json"
                )
                self.assertEqual(response.status_code, 400)


class InvitePageTest(TestCase):
    def test_continue_loads_the_whole_page(self):
        # The signed-in page differs outside the swap target, so a boosted swap would not do.
        page = self.client.get(reverse("ithibati:invite")).content.decode()
        self.assertRegex(page, r'<a[^>]*data-continue[^>]*hx-boost="false"')
