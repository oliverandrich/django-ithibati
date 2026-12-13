# django-ithibati

Passkey-only accounts for Django. People sign in with a passkey, keep recovery codes for a lost
device and join through invitations. Every password is unusable.

[Swahili, *ithibati*](https://en.wiktionary.org/wiki/ithibati): proof, evidence.

## What it provides

- Sign-in with passkeys, offered in the browser's autofill and on a button.
- Registration through invitations: open links, or links mailed to an address.
- Single-use recovery codes with a copy button, refilled when the last one is spent.
  Continue stays locked until the codes are copied or marked as saved another way.
- Passkey management: add, rename and delete; the last passkey stays.
- `confirmation_required`: sensitive views ask for a fresh passkey confirmation.
- An admin site that signs staff in with a passkey and asks for a confirmation.
- Sign-out on all devices, and address changes confirmed by a mailed link.
- English and German.

It runs on Python 3.12 to 3.15 and Django 5.2, 6.0 and 6.1, on SQLite and PostgreSQL.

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
    "BASE_TEMPLATE": "base.html",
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

Run `manage.py migrate`, then `manage.py claim`. It prints an invitation link for the first
account, which becomes a superuser.

## The user model

ithibati works with the project's `AUTH_USER_MODEL`. Its `USERNAME_FIELD` holds a username or an
address, as `ITHIBATI["IDENTIFIER"]` says. ithibati's views check the identifier through the
model's validators, so give the field `ithibati.fields.IdentifierField`:

```python
from django.contrib.auth.models import AbstractUser

from ithibati.fields import IdentifierField


class User(AbstractUser):
    username = IdentifierField("username", unique=True)

    @classmethod
    def normalize_username(cls, username):
        return super().normalize_username(username).strip().lower()
```

`IdentifierValidator` accepts up to 30 lower-case letters, digits and underscores, or an email
address in `email` mode. It reads the mode at each check, so switching modes needs no migration.
Choose the mode before the first account exists.

## Settings

Every key of `ITHIBATI` except `ORIGIN` has a default. An unknown key raises
`ImproperlyConfigured`.

| Key | Default | Meaning |
| --- | --- | --- |
| `ORIGIN` | none | The public origin, such as `https://example.com`. |
| `RP_NAME` | `""` | The name the browser shows while it creates a passkey, and the name in mails. |
| `BASE_TEMPLATE` | `"base.html"` | The template every page extends; it needs the blocks `title` and `content`. |
| `IDENTIFIER` | `"username"` | `"username"`, or `"email"` for accounts named by their address. |
| `INVITATION_DAYS` | `7` | How long an invitation works. |
| `INVITATIONS_PER_DAY` | `20` | How many invitations one account may create in 24 hours. |
| `ADDRESS_REQUESTS_PER_DAY` | `5` | How many address changes one account may ask for in 24 hours. |
| `CONFIRMATION_SECONDS` | `300` | How long a passkey confirmation unlocks sensitive views. |
| `RECOVERY_CODES` | `12` | Codes per batch. |
| `CHALLENGE_SECONDS` | `300` | How long a WebAuthn challenge stays valid. |

With `IDENTIFIER = "email"`, invitations and address changes go out by mail. The system check
`ithibati.E001` then refuses a mail backend that keeps mail on the machine, such as the console
backend, and the default `DEFAULT_FROM_EMAIL`.

## Templates and their look

The pages extend `BASE_TEMPLATE` and fill its `content` block. Each page loads
`ithibati/ithibati.css` and `ithibati/ithibati.mjs` itself, so the base template needs nothing
else.

The stylesheet uses custom properties. Set them on `:root` or on `.ithibati`:

```css
:root {
  --ithibati-accent: #0a7d55;
  --ithibati-radius: 0;
  --ithibati-font: "Inter", sans-serif;
}
```

The other properties are `--ithibati-text`, `--ithibati-muted`, `--ithibati-background`,
`--ithibati-surface`, `--ithibati-border`, `--ithibati-on-accent`, `--ithibati-danger`,
`--ithibati-mono` and `--ithibati-gap`. Every rule sits in `:where()`, so any selector of the
project wins over it.

The colours follow the page's `color-scheme`. A page without one stays light. With
`<meta name="color-scheme" content="light dark">` the pages turn dark with the system.

For a look of your own, override the templates under `templates/ithibati/` in an app listed
before `ithibati`, or in a `DIRS` directory. Leave out the include of `ithibati/_assets.html` and
load `ithibati/passkeys.mjs` from your own scripts. Its mount functions mount each element once.
A recovery code list of your own keeps the attributes of `ithibati/_codes.html`, and
`mountCodes()` from `ithibati/codes.mjs` mounts it.

## JavaScript and CSRF

`ithibati.mjs` mounts the passkey elements of a page and follows the DOM through a
`MutationObserver`. Content that htmx, Turbo or a similar library swaps in works without setup.

The script needs no CSRF cookie and no meta tag. The pages render the header and token onto the
passkey elements with `{% csrf_attributes %}`, which follows `CSRF_HEADER_NAME` and works with
`CSRF_USE_SESSIONS`. A template of your own carries the tag on the same elements:

```django
{% load ithibati %}
<div data-passkey-sign-in {% csrf_attributes %} data-options-url="..." ...>
```

## Sensitive views

```python
from ithibati.confirmation import confirmation_required


@confirmation_required
def delete_account(request):
    ...
```

Without a passkey confirmation from the last `CONFIRMATION_SECONDS`, the request goes to the
confirm page and returns afterwards.

## Mails

Each mail has three templates in `ithibati/email/`: `<name>_subject.txt`, `<name>.txt` and
`<name>.html`. The names are `invitation`, `address_link` and `address_notice`. Override any of
them under the same path. A plain-text template turns autoescaping off; the HTML one keeps it.

Every HTML mail extends `ithibati/email/base.html`, with the blocks `header`, `content` and
`footer`. Override that one template to give every mail your frame:

```django
{% extends "ithibati/email/base.html" %}
{% block header %}<img src="https://example.com/logo.png" alt="Example" width="120">{% endblock %}
```

The invitation also has a block `intro` for its first sentence.

ithibati depends on no MJML package. With [django-mjml](https://github.com/liminspace/django-mjml),
a project's `base.html` can wrap the blocks in MJML. An untested sketch:

```django
{% load mjml %}
{% mjml %}
<mjml>
  <mj-body>
    <mj-section>
      <mj-column>
        <mj-text>{% block header %}{{ site_name }}{% endblock %}</mj-text>
        <mj-text>{% block content %}{% endblock %}</mj-text>
        <mj-text>{% block footer %}{% endblock %}</mj-text>
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>
{% endmjml %}
```

A mail that does not go out keeps its invitation, and the page shows the link instead.

## Rate limits

ithibati limits invitations and address changes per account. It does not limit sign-in
attempts. To limit them, wrap ithibati's views in your own URLconf, for example with
[django-ratelimit](https://github.com/jsocol/django-ratelimit). A path listed before the include
takes the request, and `{% url 'ithibati:authentication' %}` still names the same path:

```python
from django.urls import include, path
from django_ratelimit.decorators import ratelimit

from ithibati import views as ithibati_views

limited = ratelimit(key="ip", rate="10/m", method="POST")

urlpatterns = [
    path("auth/authentication/", limited(ithibati_views.authentication)),
    path("recover/", limited(ithibati_views.recover)),
    path("", include("ithibati.urls")),
]
```

The views stay importable and the URL names stay stable for this.

## Testing

`ithibati.testing` helps a project's tests:

- `enrol(user)` stores a passkey for `user` and returns the `SoftAuthenticator` that holds its key.
- `SoftAuthenticator` answers `create()` and `get()` as a browser's `navigator.credentials` does.
- `sign_in_confirmed(client, user)` signs a test client in with a fresh confirmation.
- `identifier()` generates a valid username or address for model_bakery:

```python
BAKER_CUSTOM_FIELDS_GEN = {"ithibati.fields.IdentifierField": "ithibati.testing.identifier"}
```

## Signals

`ithibati.signals.signed_out_everywhere` is sent after an account signs out on all devices, with
the user as `user`. A project closes its own long-lived connections there.

## License

MIT. ithibati was extracted from [Sikio](https://github.com/oliverandrich/sikio).
