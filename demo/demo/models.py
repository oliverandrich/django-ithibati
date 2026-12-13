from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from ithibati.validators import UsernameValidator


class User(AbstractUser):
    """Named by username or by address, as DEMO_IDENTIFIER says at setup.

    Both fields are unique and nullable, so one migration serves both modes. Only the field
    USERNAME_FIELD names holds a value.
    """

    # Nullable, unlike AbstractUser's: only the field USERNAME_FIELD names holds a value.
    username = models.CharField(  # ty: ignore[incompatible-attribute-override]
        "username",
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        validators=[UsernameValidator()],
    )
    email = models.EmailField(  # ty: ignore[incompatible-attribute-override]
        "email address", unique=True, null=True, blank=True
    )

    USERNAME_FIELD = "email" if settings.DEMO_IDENTIFIER == "email" else "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    @classmethod
    def normalize_username(cls, username):
        username = super().normalize_username(username)
        return username.strip().lower() if isinstance(username, str) else username

    def clean(self) -> None:
        super().clean()
        # AbstractUser.clean() turns a missing address into "", which a second account repeats.
        self.email = self.email or None
