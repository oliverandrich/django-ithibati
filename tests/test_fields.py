from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase, override_settings
from model_bakery import baker

from ithibati.fields import IdentifierField, IdentifierValidator

USERNAME = {"ORIGIN": "https://testserver"}
EMAIL = {**USERNAME, "IDENTIFIER": "email"}


class IdentifierValidatorTest(SimpleTestCase):
    def assert_valid(self, value: str) -> None:
        IdentifierValidator()(value)

    def assert_invalid(self, value: str) -> None:
        with self.assertRaises(ValidationError):
            IdentifierValidator()(value)

    @override_settings(ITHIBATI=USERNAME)
    def test_a_username_is_lower_case_letters_digits_and_underscores(self):
        for value in ("ada", "ada_99", "a" * 30):
            with self.subTest(value=value):
                self.assert_valid(value)
        for value in ("", "Ada", "ada lovelace", "ada@example.org", "a" * 31):
            with self.subTest(value=value):
                self.assert_invalid(value)

    @override_settings(ITHIBATI=EMAIL)
    def test_an_address_needs_one_at_and_no_spaces(self):
        self.assert_valid("ada@example.org")
        for value in ("ada", "ada@", '"a b"@example.org', "ada@example.org "):
            with self.subTest(value=value):
                self.assert_invalid(value)

    def test_validators_compare_equal_so_migrations_stay_stable(self):
        self.assertEqual(IdentifierValidator(), IdentifierValidator())
        self.assertEqual(len({IdentifierValidator(), IdentifierValidator()}), 1)


class IdentifierFieldTest(SimpleTestCase):
    def test_it_fits_an_address_and_validates_the_identifier(self):
        _name, path, _args, kwargs = IdentifierField().deconstruct()
        self.assertEqual(path, "ithibati.fields.IdentifierField")
        self.assertEqual(kwargs["max_length"], 254)
        self.assertEqual(kwargs["validators"], [IdentifierValidator()])


class GeneratedIdentifierTest(TestCase):
    def test_model_bakery_generates_identifiers_of_the_current_mode(self):
        for settings in (USERNAME, EMAIL):
            with (
                self.subTest(identifier=settings.get("IDENTIFIER", "username")),
                override_settings(ITHIBATI=settings),
            ):
                IdentifierValidator()(baker.make(get_user_model()).username)
