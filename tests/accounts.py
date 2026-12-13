"""Accounts for the tests, in either identifier mode of tests.testapp.User."""

import secrets
import unittest
from contextlib import contextmanager
from unittest import mock

from django.contrib.auth import get_user_model
from model_bakery import baker

from ithibati import conf


@contextmanager
def addressed():
    """Names accounts by their address, as a project with USERNAME_FIELD = "email" does."""
    with mock.patch.object(get_user_model(), "USERNAME_FIELD", "email"):
        yield


def account(**fields):
    """An account with a valid identifier, unless `fields` names one.

    Both identifier fields are nullable, and model_bakery leaves nullable fields empty.
    """
    user_model = get_user_model()
    name = secrets.token_hex(6)
    default = f"{name}@example.org" if conf.identifier() == "email" else name
    fields.setdefault(user_model.USERNAME_FIELD, default)
    return baker.make(user_model, **fields)


class AddressedTests(unittest.TestCase):
    """A base for test cases whose accounts are named by their address; list it first."""

    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(addressed())
        super().setUpClass()
