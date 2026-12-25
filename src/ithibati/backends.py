"""Signs an account in with a passkey assertion, through django.contrib.auth.authenticate()."""

import json
from typing import Any

from cryptography.exceptions import UnsupportedAlgorithm
from django.contrib.auth.backends import ModelBackend
from django.utils import timezone
from webauthn import verify_authentication_response
from webauthn.helpers import base64url_to_bytes
from webauthn.helpers.exceptions import WebAuthnException

from ithibati import conf
from ithibati.models import Passkey

# What py_webauthn and cryptography raise for a credential they refuse or cannot read.
# The JSON may hold any type at any place, which ends in the built-in exceptions.
REFUSED = (
    WebAuthnException,
    UnsupportedAlgorithm,
    AttributeError,
    KeyError,
    RecursionError,
    TypeError,
    ValueError,
)


class PasskeyBackend(ModelBackend):
    """ModelBackend's permissions and active check, with passkeys in place of passwords."""

    def authenticate(
        self, request, username=None, password=None, *, credential=None, challenge=None, **kwargs
    ):
        if credential is None or challenge is None:
            return None

        try:
            data: dict[str, Any] = (
                json.loads(credential) if isinstance(credential, str) else credential
            )
            credential_id = base64url_to_bytes(data["rawId"])
            handle = base64url_to_bytes(data["response"].get("userHandle") or "")
        except REFUSED:
            return None

        passkey = Passkey.objects.select_related("user").filter(credential_id=credential_id).first()
        if passkey is None or not self.user_can_authenticate(passkey.user):
            return None

        # py_webauthn does not compare the user handle with the passkey's account.
        if handle and handle != bytes(passkey.user_handle):
            return None

        try:
            verified = verify_authentication_response(
                credential=data,
                expected_challenge=challenge,
                expected_rp_id=conf.rp_id(),
                expected_origin=conf.origin(),
                credential_public_key=bytes(passkey.public_key),
                credential_current_sign_count=passkey.sign_count,
            )
        except REFUSED:
            return None

        passkey.sign_count = verified.new_sign_count
        passkey.last_used_at = timezone.now()
        passkey.save(update_fields=["sign_count", "last_used_at"])
        return passkey.user
