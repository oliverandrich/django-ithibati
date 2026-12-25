"""Passkey flows in Chromium with a virtual authenticator. Run with `mise run test-browser`."""

import io
import re

from django.core import mail
from django.core.management import call_command
from playwright.sync_api import expect

from ithibati import address
from ithibati.models import Invitation, Passkey, RecoveryCode, digest
from ithibati.testing import enrol
from tests.accounts import AddressedTests, account
from tests.browser import BrowserTestCase
from tests.testapp.models import User


class PasskeyBrowserTest(BrowserTestCase):
    def test_claim_register_and_sign_in_again(self):
        out = io.StringIO()
        call_command("claim", stdout=out)
        self.page.goto(out.getvalue().strip())
        self.assertNotIn("#", self.page.url)

        self.page.fill("#username", " Chief ")
        self.page.click("[data-passkey-form] button")
        self.page.wait_for_selector("[data-registered]:not([hidden])")
        self.assertEqual(self.page.locator("[data-recovery-codes] li").count(), 12)

        codes = self.page.locator("[data-recovery-codes] li").all_inner_texts()
        proceed = self.page.locator("[data-continue]")
        expect(proceed).to_have_attribute("aria-disabled", "true")

        proceed.click(force=True)
        self.assertIn("/invite/", self.page.url)

        self.context.grant_permissions(["clipboard-read", "clipboard-write"])
        self.page.click("[data-copy-codes]")
        expect(self.page.locator("[data-copy-codes]")).to_have_text("Copied")
        self.assertEqual(self.page.evaluate("navigator.clipboard.readText()"), "\n".join(codes))
        expect(proceed).not_to_have_attribute("aria-disabled", "true")

        proceed.click()
        self.assertEqual(self.signed_in_as(), "chief")
        self.assertTrue(User.objects.get(username="chief").is_superuser)

        self.page.evaluate(
            """() => fetch('/logout/', {method: 'POST',
                headers: {'X-CSRFToken': document.cookie.match(/csrftoken=([^;]+)/)[1]}})"""
        )

        # Autofill offers the new passkey, and the authenticator confirms it at once.
        self.page.goto(self.url("/login/"))
        self.assertEqual(self.signed_in_as(), "chief")

    def test_sign_in_with_the_button_where_autofill_is_missing(self):
        self.holds_passkey_of(account(username="ada"))
        self.without_autofill()
        self.page.goto(self.url("/login/"))
        expect(self.page.locator("[data-passkey-message]")).to_have_text("")

        self.page.click("[data-passkey-button]")
        self.assertEqual(self.signed_in_as(), "ada")

    def test_a_sign_in_element_swapped_into_the_page_works(self):
        # As htmx or Turbo would: the element leaves the page and a fresh copy arrives.
        self.holds_passkey_of(account(username="ada"))
        self.without_autofill()
        self.page.goto(self.url("/login/"))
        self.page.evaluate(
            """async () => {
                const html = await (await fetch('/login/')).text();
                const fresh = new DOMParser().parseFromString(html, 'text/html')
                    .querySelector('[data-passkey-sign-in]');
                document.querySelector('[data-passkey-sign-in]').replaceWith(fresh);
            }"""
        )

        self.page.click("[data-passkey-button]")

        self.assertEqual(self.signed_in_as(), "ada")

    def test_sign_in_with_a_recovery_code(self):
        code = RecoveryCode.replace_for(account(username="ada"))[0]
        self.page.goto(self.url("/login/"))
        self.page.click("a[href='/recover/']")
        self.page.fill("input[name=code]", code.upper())
        self.page.click("form button")

        self.assertEqual(self.signed_in_as(), "ada")

    def test_the_last_recovery_code_shows_new_ones_and_a_second_way_on(self):
        user = account(username="ada")
        code = RecoveryCode.replace_for(user)[0]
        RecoveryCode.objects.filter(user=user).exclude(code_hash=digest(code)).delete()

        self.page.goto(self.url("/recover/"))
        self.page.fill("input[name=code]", code)
        self.page.click("form button")

        proceed = self.page.locator("[data-continue]")
        expect(proceed).to_have_attribute("aria-disabled", "true")
        expect(proceed).to_have_css("opacity", "0.5")

        self.page.click("[data-codes-saved] button")
        expect(proceed).not_to_have_attribute("aria-disabled", "true")

        proceed.click()
        self.assertEqual(self.signed_in_as(), "ada")

    def recover_with_a_code(self, user):
        # A sign-in with a recovery code confirms nothing; sensitive pages ask for a confirmation.
        code = RecoveryCode.replace_for(user)[0]
        self.page.goto(self.url("/recover/"))
        self.page.fill("input[name=code]", code)
        self.page.click(".ithibati form button")
        self.page.wait_for_url(self.url("/"))

    def test_add_a_passkey_after_a_confirmation(self):
        user = account()
        self.holds_passkey_of(user)
        self.recover_with_a_code(user)

        self.page.goto(self.url("/account/passkeys/"))
        self.page.click("[data-passkey-add] button")
        self.page.wait_for_url("**/account/confirm/**")
        self.page.click("[data-passkey-sign-in] button")
        self.page.wait_for_url(self.url("/account/passkeys/"))

        # A second device: an authenticator without the account's passkey.
        self.cdp.send(
            "WebAuthn.removeVirtualAuthenticator", {"authenticatorId": self.authenticator_id}
        )
        self.add_authenticator()

        self.page.click("[data-passkey-add] button")
        self.page.locator("input[name=label]").nth(1).wait_for()

        self.assertEqual(Passkey.objects.filter(user=user).count(), 2)

    def test_delete_a_passkey_after_a_confirmation(self):
        user = account()
        self.holds_passkey_of(user)
        enrol(user)
        self.recover_with_a_code(user)

        self.page.goto(self.url("/account/passkeys/"))
        self.page.locator("form[action$='/delete/'] button").last.click()
        self.page.wait_for_url("**/account/confirm/**")
        self.page.click("[data-passkey-sign-in] button")
        self.page.wait_for_url(self.url("/account/passkeys/"))
        self.page.locator("form[action$='/delete/'] button").last.click()

        expect(self.page.locator("input[name=label]")).to_have_count(1)
        self.assertEqual(Passkey.objects.filter(user=user).count(), 1)

    def test_a_press_without_a_connection_shows_a_message(self):
        self.without_autofill()
        self.page.goto(self.url("/login/"))
        self.context.set_offline(True)
        self.page.click("[data-passkey-button]")

        expect(self.page.locator("[data-passkey-message]")).to_have_text(
            "Signing in did not work. Please try again."
        )

    def test_the_button_is_disabled_until_the_autofill_options_arrive(self):
        held = []
        self.page.route("**/auth/authentication/options/", held.append)
        with self.page.expect_request("**/auth/authentication/options/"):
            self.page.goto(self.url("/login/"))

        button = self.page.locator("[data-passkey-button]")
        expect(button).to_be_disabled()
        expect(button).to_have_css("opacity", "0.5")

        held[0].continue_()
        expect(button).to_be_enabled(timeout=2_000)
        expect(button).to_have_css("opacity", "1")

    def test_a_recovery_code_leads_to_the_page_asked_for(self):
        code = RecoveryCode.replace_for(account())[0]
        self.page.goto(self.url("/account/passkeys/"))
        self.page.click("a[href^='/recover/']")
        self.page.fill("input[name=code]", code)
        self.page.click(".ithibati form button")
        self.page.wait_for_url(self.url("/account/passkeys/"))

    def test_the_admin_opens_after_a_passkey_sign_in(self):
        self.holds_passkey_of(account(is_staff=True, is_superuser=True))
        self.page.goto(self.url("/login/"))
        self.page.wait_for_url(self.url("/"))
        self.page.goto(self.url("/admin/"))
        self.assertIn("Site administration", self.page.title())

    def test_the_admin_asks_for_a_confirmation_after_a_recovery_code(self):
        admin = account(is_staff=True, is_superuser=True)
        self.holds_passkey_of(admin)
        self.recover_with_a_code(admin)

        self.page.goto(self.url("/admin/"))
        self.page.wait_for_url("**/account/confirm/**")
        self.page.click("[data-passkey-sign-in] button")
        self.page.wait_for_url(self.url("/admin/"))

        self.assertIn("Site administration", self.page.title())

    def test_the_pages_carry_the_stylesheet(self):
        self.page.goto(self.url("/login/"))
        button = self.page.locator("[data-passkey-button]")
        self.assertEqual(
            button.evaluate("button => getComputedStyle(button).backgroundColor"),
            "rgb(47, 91, 211)",
        )


class AddressedBrowserTest(AddressedTests, BrowserTestCase):
    def test_the_sign_in_field_takes_an_address(self):
        self.page.goto(self.url("/login/"))
        field = self.page.locator("#username")
        expect(self.page.locator("label[for=username]")).to_have_text("Email address")
        self.assertEqual(field.evaluate("input => input.type"), "email")
        self.assertEqual(field.get_attribute("autocomplete"), "email webauthn")

    def test_an_addressed_invitation_shows_its_address_locked(self):
        _invitation, token = Invitation.issue(identifier="ada@example.org")
        self.page.goto(self.url(f"/invite/#{token}"))
        field = self.page.locator("#username")
        expect(field).to_have_value("ada@example.org")
        self.assertTrue(field.evaluate("input => input.readOnly"))

    def test_the_link_names_the_new_address_and_a_press_takes_it(self):
        ada = account(username="ada@example.org")
        address.request(ada, "ada@new.example")
        link = re.search(r"https?://\S+", str(mail.outbox[-1].body))
        assert link

        self.sign_in(ada)
        self.page.goto(link.group())
        self.assertNotIn("#", self.page.url)
        expect(self.page.locator("#address-confirm")).to_contain_text("ada@new.example")

        self.page.locator("#address-confirm button").click()
        expect(self.page.locator("#address-changed")).to_contain_text("ada@new.example")
        self.assertIsNone(self.page.evaluate("sessionStorage.getItem('ithibati.address')"))

        ada.refresh_from_db()
        self.assertEqual(ada.email, "ada@new.example")
