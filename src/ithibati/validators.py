"""Rules for identifiers: UsernameValidator is optional, AddressValidator always applies."""

import re

from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator, RegexValidator
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _

# validate_email takes quoted local parts and Unicode spaces, such as "eve@other.example"@x.org.
# Such an address reads as another domain, so an identifier must not have one.
ADDRESS_PATTERN = r"\A[^@\s\"]+@[^@\s]+\Z"


@deconstructible
class UsernameValidator(RegexValidator):
    """Accepts up to 30 lower-case letters, digits and underscores.

    Django's own UnicodeUsernameValidator also takes capitals, @, ., + and -.
    A user model that lowers the input in normalize_username() accepts any case.
    """

    regex = r"\A[a-z0-9_]{1,30}\Z"
    message = _("Use up to 30 lower-case letters, digits and underscores.")


@deconstructible
class AddressValidator(EmailValidator):
    """Accepts an address that EmailValidator accepts and that has no quoted local part.

    ithibati applies it to every new address; a model may also list it on its EmailField.
    """

    def __call__(self, value: str | None) -> None:
        super().__call__(value)  # refuses None and ""
        if not re.fullmatch(ADDRESS_PATTERN, value or ""):
            raise ValidationError(self.message, code=self.code, params={"value": value})
