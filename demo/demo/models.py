from django.contrib.auth.models import AbstractUser

from ithibati.fields import IdentifierField


class User(AbstractUser):
    username = IdentifierField("username", unique=True)

    @classmethod
    def normalize_username(cls, username):
        return super().normalize_username(username).strip().lower()
