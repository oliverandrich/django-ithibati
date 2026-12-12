"""A project's user model, as ithibati expects one: its USERNAME_FIELD validates the identifier."""

from django.contrib.auth.models import AbstractUser

from ithibati.fields import IdentifierField


class User(AbstractUser):
    username = IdentifierField(
        "username", unique=True, error_messages={"unique": "This account exists already."}
    )

    @classmethod
    def normalize_username(cls, username):
        return super().normalize_username(username).strip().lower()

    def save(self, *args, **kwargs) -> None:
        self.username = self.normalize_username(self.username)
        super().save(*args, **kwargs)
