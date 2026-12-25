import contextlib
import threading
from unittest import mock

from django.contrib.auth import SESSION_KEY
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse

from ithibati.models import RecoveryCode, digest
from tests.accounts import account


class RecoveryTest(TestCase):
    def setUp(self):
        self.user = account()
        self.codes = RecoveryCode.replace_for(self.user)

    def recover(self, code, **extra):
        return self.client.post(reverse("ithibati:recover"), {"code": code, **extra})

    def test_the_login_page_links_to_recovery(self):
        self.assertContains(self.client.get(reverse("ithibati:login")), reverse("ithibati:recover"))

    def test_the_link_to_recovery_keeps_the_next_page(self):
        page = self.client.get(reverse("ithibati:login"), {"next": "/queue?a=1&b=2"})
        self.assertContains(page, 'href="/recover/?next=/queue%3Fa%3D1%26b%3D2"')

    def test_a_code_signs_in_once(self):
        response = self.recover(self.codes[0])
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertEqual(self.client.session[SESSION_KEY], str(self.user.pk))

        self.client.logout()
        response = self.recover(self.codes[0])
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_a_code_sign_in_is_no_confirmation(self):
        # Only a passkey sign-in counts; after a code, sensitive views ask for a confirmation.
        self.recover(self.codes[0])
        page = self.client.get(reverse("ithibati:recovery_codes"))
        self.assertEqual(page.status_code, 302)
        self.assertIn(reverse("ithibati:confirm"), page["Location"])

    def test_spaces_hyphens_and_case_do_not_matter(self):
        code = self.codes[0]
        typed = f" {code[:4].upper()}-{code[4:8]} {code[8:]} "
        self.assertEqual(self.recover(typed).status_code, 302)

    def test_a_failure_while_replacing_keeps_the_old_codes(self):
        with (
            mock.patch("ithibati.models.digest", side_effect=RuntimeError),
            self.assertRaises(RuntimeError),
        ):
            RecoveryCode.replace_for(self.user)

        self.assertEqual(RecoveryCode.objects.filter(user=self.user).count(), 12)

    def test_an_unknown_code_is_refused(self):
        response = self.recover("not-a-code")
        self.assertContains(response, "not valid")
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_an_inactive_account_is_refused(self):
        self.user.is_active = False
        self.user.save()
        self.assertEqual(self.recover(self.codes[0]).status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertFalse(RecoveryCode.objects.filter(used_at__isnull=False).exists())

    def test_the_last_code_brings_a_new_set_shown_once(self):
        for code in self.codes[:-1]:
            self.recover(code)
            self.client.logout()

        response = self.recover(self.codes[-1])
        self.assertEqual(response.status_code, 200)

        fresh = response.context["recovery_codes"]
        self.assertEqual(len(fresh), 12)
        for code in fresh:
            self.assertContains(response, code)

        stored = set(
            RecoveryCode.objects.filter(user=self.user).values_list("code_hash", flat=True)
        )
        self.assertEqual(stored, {digest(code) for code in fresh})
        self.assertEqual(self.client.session[SESSION_KEY], str(self.user.pk))

    def test_the_next_page_is_followed_on_this_site_only(self):
        response = self.recover(self.codes[0], next="/queue")
        self.assertRedirects(response, "/queue", fetch_redirect_response=False)
        self.client.logout()
        response = self.recover(self.codes[1], next="https://evil.example/")
        self.assertRedirects(response, "/", fetch_redirect_response=False)


# Row locks need a database that holds them; SQLite in memory gives each thread its own database.
@skipUnlessDBFeature("has_select_for_update")
class ConcurrentRecoveryTest(TransactionTestCase):
    def twice_at_once(self, call) -> list:
        """What two threads return that run `call` at the same time."""

        results = []

        def run():
            try:
                results.append(call())
            finally:
                connection.close()

        threads = [threading.Thread(target=run) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        return results

    def test_two_requests_with_one_code_sign_in_once(self):
        code = RecoveryCode.replace_for(account())[0]
        both_found_it = threading.Barrier(2, timeout=10)
        real_atomic = transaction.atomic

        def atomic_after_both_lookups(*args, **kwargs):
            # Both requests have found the unspent code before either spends it.
            both_found_it.wait()
            return real_atomic(*args, **kwargs)

        with mock.patch("ithibati.models.transaction.atomic", atomic_after_both_lookups):
            results = self.twice_at_once(lambda: RecoveryCode.redeem(code)[0])

        self.assertEqual(sorted(result is None for result in results), [False, True])

    def test_two_replacements_at_once_leave_one_set(self):
        user = account()
        both_deleted = threading.Barrier(2)
        real_digest = digest

        def digest_after_both_deletions(secret):
            # Without a lock both threads get here; with one, the first waits in vain and goes on.
            with contextlib.suppress(threading.BrokenBarrierError):
                both_deleted.wait(timeout=1)
            return real_digest(secret)

        with mock.patch("ithibati.models.digest", digest_after_both_deletions):
            self.twice_at_once(lambda: RecoveryCode.replace_for(user))

        self.assertEqual(RecoveryCode.objects.filter(user=user).count(), 12)
