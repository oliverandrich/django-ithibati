"""A project's user model that chooses its identifier at setup, as Sikio does.

Both fields are unique and nullable, so one migration serves both modes. Only the field
USERNAME_FIELD names holds a value; the tests switch it through tests.accounts.addressed().
"""

from django.contrib.auth.models import AbstractUser
from django.db import models

from ithibati.validators import UsernameValidator


class User(AbstractUser):
    # Nullable, unlike AbstractUser's: only the field USERNAME_FIELD names holds a value.
    username = models.CharField(
        "username",
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        validators=[UsernameValidator()],
        error_messages={"unique": "This account exists already."},
    )
    email = models.EmailField(
        "email address",
        unique=True,
        null=True,
        blank=True,
        error_messages={"unique": "This account exists already."},
    )

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    @classmethod
    def normalize_username(cls, username):
        # The field of the other mode is None; there is nothing to normalise.
        username = super().normalize_username(username)
        return username.strip().lower() if isinstance(username, str) else username

    def clean(self) -> None:
        super().clean()
        # AbstractUser.clean() turns a missing address into "", which a second account repeats.
        # django-stubs keeps AbstractUser's non-null type for the field.
        self.email = self.email or None  # ty: ignore[invalid-assignment]

    def save(self, *args, **kwargs) -> None:
        setattr(self, self.USERNAME_FIELD, self.normalize_username(self.get_username()))
        super().save(*args, **kwargs)
