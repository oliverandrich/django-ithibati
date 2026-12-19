# Getting started

## Requirements

- Python 3.12 to 3.15, Django 5.2, 6.0 or 6.1.
- SQLite or PostgreSQL. See [Databases](design.md#databases) for MySQL, MariaDB and Oracle.
- A user model of your own, named by username or by address.
- HTTPS in production. Browsers create passkeys only in a secure context; `localhost` counts as one.

## Installation

```shell
uv add django-ithibati
```

```python
INSTALLED_APPS = [
    # In place of django.contrib.admin: its site signs in with a passkey.
    "ithibati.apps.AdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.messages",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "ithibati",
    # ...
]

AUTHENTICATION_BACKENDS = ["ithibati.backends.PasskeyBackend"]

ITHIBATI = {
    # Required: the public origin. Passkeys are bound to its host.
    "ORIGIN": "https://example.com",
    "RP_NAME": "Example",
}

LOGIN_URL = "ithibati:login"
```

```python
# urls.py
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("ithibati.urls")),
]
```

[Settings](settings.md) lists every key of `ITHIBATI`.

## The user model

ithibati works with the project's `AUTH_USER_MODEL`.
The field behind `USERNAME_FIELD` decides how accounts are named:
an `EmailField` names them by their address, any other field by a username.
ithibati checks a new identifier through that field's validators and uniqueness.

Choose the mode before the first account exists, and keep it.
The system check `ithibati.E002` stops `migrate` when accounts lack the identifier `USERNAME_FIELD` names.

### Named by username

`AbstractUser` works as it is.
`UsernameValidator` limits names to 30 lower-case letters, digits and underscores, if you want that:

```python
from django.contrib.auth.models import AbstractUser
from django.db import models

from ithibati.validators import UsernameValidator


class User(AbstractUser):
    username = models.CharField(
        "username", max_length=30, unique=True, validators=[UsernameValidator()]
    )
```

### Named by address

```python
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    username = None
    email = models.EmailField("email address", unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
```

Invitations and address changes then go out by mail; see [Addresses and mail](mail.md).
Django's `UserManager` and `UserAdmin` expect a username.
A model without one needs its own, as for any user model named by address.

### Chosen at setup

An application that its operators install may leave the choice to them.
Keep both fields, unique and nullable, so one migration serves both modes.
A setting chooses `USERNAME_FIELD`, and the other field stays empty:

```python
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from ithibati.validators import UsernameValidator


class User(AbstractUser):
    username = models.CharField(
        "username",
        max_length=30,
        unique=True,
        null=True,
        blank=True,
        validators=[UsernameValidator()],
    )
    email = models.EmailField("email address", unique=True, null=True, blank=True)

    USERNAME_FIELD = "email" if settings.ACCOUNT_IDENTITY == "email" else "username"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = []

    @classmethod
    def normalize_username(cls, username):
        username = super().normalize_username(username)
        return username.strip().lower() if isinstance(username, str) else username

    def clean(self):
        super().clean()
        # AbstractUser.clean() turns a missing address into "", which a second account repeats.
        self.email = self.email or None
```

Django keeps `USERNAME_FIELD` out of migrations, so the setting needs none.
`ithibati.E002` refuses a change of the setting once accounts exist.

## The base template

Every page extends `base.html` and fills its blocks `title` and `content`.
`ITHIBATI["BASE_TEMPLATE"]` names another template.
The pages load their own stylesheet and script, so the base template needs nothing else.
[Templates and styling](templates.md) explains how to change their look.

## The first account

```shell
python manage.py migrate
python manage.py claim
```

`claim` prints an invitation link for the first account, which becomes a superuser.
Open it, choose a name and create a passkey.
The page then shows the recovery codes once.
Each later account joins through an invitation from `/invitations/`.

## The pages

`ithibati.urls` serves these pages, in the namespace `ithibati`:

| Path | Name | Page |
| --- | --- | --- |
| `login/` | `login` | Sign-in, with autofill and a button |
| `recover/` | `recover` | Sign-in with a recovery code |
| `invite/` | `invite` | Registration through an invitation link |
| `account/passkeys/` | `passkeys` | Add, rename and delete passkeys; sign out on all devices |
| `account/recovery-codes/` | `recovery_codes` | A new set of recovery codes |
| `account/address/` | `address` | A new address, in `email` mode |
| `invitations/` | `invitations` | Invitations of the signed-in account |
| `account/confirm/` | `confirm` | The passkey confirmation of sensitive views |

The other paths under `auth/` are JSON endpoints of the passkey ceremonies.

## Next steps

- [Sensitive views](confirmation.md) asks for a fresh passkey before an action.
- [Addresses and mail](mail.md) names accounts by their address and mails invitations.
- [Deployment](deployment.md) lists what production needs.
