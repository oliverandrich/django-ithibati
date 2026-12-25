"""The base of the browser tests, which run in Chromium with `mise run test-browser`."""

import base64
import os

import pytest
from cryptography.hazmat.primitives import serialization
from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import Client, override_settings
from playwright.sync_api import sync_playwright

from ithibati.testing import enrol, sign_in_confirmed

AUTHENTICATOR = {
    "protocol": "ctap2",
    "transport": "internal",
    "hasResidentKey": True,
    "hasUserVerification": True,
    "isUserVerified": True,
    # Confirms every ceremony at once, as a person touching the sensor would.
    "automaticPresenceSimulation": True,
}


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


@pytest.mark.browser
class BrowserTestCase(StaticLiveServerTestCase):
    """One Chromium page per test with a virtual authenticator; a page error fails the test."""

    host = "localhost"  # WebAuthn needs a secure context; localhost is one without TLS.

    @classmethod
    def setUpClass(cls):
        # Playwright's sync API runs an event loop, which Django would take for async code.
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
        super().setUpClass()

        cls.origin = override_settings(
            ITHIBATI={**settings.ITHIBATI, "ORIGIN": cls.live_server_url}
        )
        cls.origin.enable()

        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.origin.disable()
        super().tearDownClass()
        del os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"]

    def setUp(self):
        self.context = self.browser.new_context()
        self.page = self.context.new_page()
        self.page.set_default_timeout(10_000)
        self.page_errors: list[str] = []
        self.page.on("pageerror", lambda error: self.page_errors.append(str(error)))

        self.cdp = self.context.new_cdp_session(self.page)
        self.cdp.send("WebAuthn.enable")
        self.authenticator_id = self.add_authenticator()

    def tearDown(self):
        self.context.close()
        self.assertEqual(self.page_errors, [])

    def add_authenticator(self) -> str:
        return self.cdp.send("WebAuthn.addVirtualAuthenticator", {"options": AUTHENTICATOR})[
            "authenticatorId"
        ]

    def holds_passkey_of(self, user) -> None:
        """Puts a passkey of `user` into the browser's authenticator."""

        authenticator = enrol(user)
        key = authenticator.key.private_bytes(
            serialization.Encoding.DER,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )

        credential = {
            "credentialId": b64(authenticator.credential_id),
            "isResidentCredential": True,
            "rpId": "localhost",
            "privateKey": b64(key),
            "userHandle": b64(authenticator.user_handle),
            "signCount": 0,
        }

        self.cdp.send(
            "WebAuthn.addCredential",
            {"authenticatorId": self.authenticator_id, "credential": credential},
        )

    def without_autofill(self) -> None:
        self.page.add_init_script(
            "PublicKeyCredential.isConditionalMediationAvailable = async () => false"
        )

    def url(self, path: str) -> str:
        return f"{self.live_server_url}{path}"

    def sign_in(self, user, *, confirmed: bool = False) -> None:
        """Gives the browser a session of `user`, with a fresh passkey confirmation if asked."""

        client = Client()
        if confirmed:
            sign_in_confirmed(client, user)
        else:
            client.force_login(user)

        cookie = client.cookies[settings.SESSION_COOKIE_NAME].value
        self.context.add_cookies(
            [{"name": settings.SESSION_COOKIE_NAME, "value": cookie, "url": self.live_server_url}]
        )

    def signed_in_as(self) -> str:
        """The account the home page names; it lies at LOGIN_REDIRECT_URL."""

        self.page.wait_for_url(self.url("/"))
        return self.page.locator("#home").inner_text()
