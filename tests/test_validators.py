from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from ithibati.validators import AddressValidator, UsernameValidator


class UsernameValidatorTest(SimpleTestCase):
    def test_a_username_is_lower_case_letters_digits_and_underscores(self):
        for value in ("ada", "ada_99", "a" * 30):
            with self.subTest(value=value):
                UsernameValidator()(value)

        for value in ("", "Ada", "ada lovelace", "ada@example.org", "a" * 31):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                UsernameValidator()(value)

    def test_validators_compare_equal_so_migrations_stay_stable(self):
        self.assertEqual(UsernameValidator(), UsernameValidator())


class AddressValidatorTest(SimpleTestCase):
    def test_an_address_needs_one_at_and_no_quotes_or_spaces(self):
        AddressValidator()("ada@example.org")
        for value in ("ada", "ada@", '"a b"@example.org', '"eve@other.example"@x.org', "a @x.org"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                AddressValidator()(value)

    def test_validators_compare_equal_so_migrations_stay_stable(self):
        self.assertEqual(AddressValidator(), AddressValidator())
