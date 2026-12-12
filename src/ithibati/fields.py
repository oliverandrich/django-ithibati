"""A field for the user model's USERNAME_FIELD that holds a username or an address.

ithibati checks no identifier itself; the user model's validators do. IdentifierField brings
IdentifierValidator, which checks the form ITHIBATI["IDENTIFIER"] names.
"""

import re

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import models
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _

from ithibati import conf

# Lower-case letters, digits and the underscore. A user model that lowers the input in
# normalize_username() accepts any case from the person signing up.
USERNAME_PATTERN = r"\A[a-z0-9_]{1,30}\Z"

# Loose on purpose: validate_email checks the address closely, this refuses what it lets pass.
ADDRESS_PATTERN = r"\A[^@\s]+@[^@\s]+\Z"


@deconstructible
class IdentifierValidator:
    """Checks a username or an address, as ITHIBATI["IDENTIFIER"] says at the time of the check.

    A migration records the class alone, so changing the mode creates no migration.
    """

    def __call__(self, value: str) -> None:
        if conf.identifier() == "email":
            # validate_email takes quoted local parts and Unicode spaces; the pattern refuses both.
            try:
                validate_email(value)
                valid = re.fullmatch(ADDRESS_PATTERN, value) is not None
            except ValidationError:
                valid = False
            if not valid:
                raise ValidationError(
                    _("Enter an address such as grace@example.org."), code="invalid"
                )
        elif not re.fullmatch(USERNAME_PATTERN, value):
            raise ValidationError(
                _("Use up to 30 lower-case letters, digits and underscores."), code="invalid"
            )

    def __eq__(self, other: object) -> bool:
        return isinstance(other, IdentifierValidator)

    def __hash__(self) -> int:
        return hash(IdentifierValidator)


class IdentifierField(models.CharField):
    """A username or an address. A class of its own, so model_bakery generates valid values.

    ithibati.testing.identifier is the generator; see BAKER_CUSTOM_FIELDS_GEN.
    """

    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("max_length", 254)
        kwargs.setdefault("validators", [IdentifierValidator()])
        super().__init__(*args, **kwargs)
