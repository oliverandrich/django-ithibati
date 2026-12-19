# django-ithibati

[![Tests](https://img.shields.io/github/actions/workflow/status/oliverandrich/django-ithibati/test.yml?branch=main)](https://github.com/oliverandrich/django-ithibati/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/django-ithibati.svg)](https://pypi.org/project/django-ithibati/)
[![Docs](https://readthedocs.org/projects/django-ithibati/badge/?version=latest)](https://django-ithibati.readthedocs.io/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![License](https://img.shields.io/pypi/l/django-ithibati)](https://github.com/oliverandrich/django-ithibati/blob/main/LICENSE)
[![Django versions](https://img.shields.io/pypi/frameworkversions/django/django-ithibati)](https://pypi.org/project/django-ithibati/)
[![Python versions](https://img.shields.io/pypi/pyversions/django-ithibati)](https://pypi.org/project/django-ithibati/)
[![Downloads](https://static.pepy.tech/badge/django-ithibati)](https://pepy.tech/project/django-ithibati)
[![Downloads/month](https://static.pepy.tech/badge/django-ithibati/month)](https://pepy.tech/project/django-ithibati)

Passkey-only accounts for Django. People sign in with a passkey, keep recovery codes for a lost
device and join through invitations. Every password is unusable.

[Swahili, *ithibati*](https://en.wiktionary.org/wiki/ithibati): proof, evidence.

## Features

- Sign-in with passkeys, offered in the browser's autofill and on a button. See [Getting started](https://django-ithibati.readthedocs.io/en/latest/getting-started.html).
- Registration through invitations: open links, or links mailed to an address. See [Addresses and mail](https://django-ithibati.readthedocs.io/en/latest/mail.html).
- Single-use recovery codes with a copy button, refilled when the last one is spent. See [Design](https://django-ithibati.readthedocs.io/en/latest/design.html).
- `confirmation_required` asks for a fresh passkey before sensitive views. See [Sensitive views](https://django-ithibati.readthedocs.io/en/latest/confirmation.html).
- An admin site that signs staff in with a passkey and asks for a confirmation.
- Neutral templates styled by custom properties, with dark mode. See [Templates and styling](https://django-ithibati.readthedocs.io/en/latest/templates.html).
- Works with htmx, Turbo or plain pages, and with any CSRF setting. See [JavaScript and CSRF](https://django-ithibati.readthedocs.io/en/latest/javascript.html).
- Helpers for a project's tests: a software authenticator and a confirmed sign-in. See [Testing](https://django-ithibati.readthedocs.io/en/latest/testing.html).
- Translations: English and German. See [Templates and styling](https://django-ithibati.readthedocs.io/en/latest/templates.html#translations).

## Quickstart

It needs Python 3.12+ and Django 5.2+, on SQLite or PostgreSQL.

```shell
uv add django-ithibati
```

Name accounts by username or by address in your user model, then configure the app:

```python
INSTALLED_APPS = [
    "ithibati.apps.AdminConfig",  # in place of django.contrib.admin
    # django.contrib.auth, contenttypes, messages, sessions, staticfiles ...
    "ithibati",
]
AUTHENTICATION_BACKENDS = ["ithibati.backends.PasskeyBackend"]
ITHIBATI = {"ORIGIN": "https://example.com", "RP_NAME": "Example"}
LOGIN_URL = "ithibati:login"
```

```python
urlpatterns = [path("admin/", admin.site.urls), path("", include("ithibati.urls"))]
```

Run `manage.py migrate`, then `manage.py claim`. It prints an invitation link for the first
account, which becomes a superuser.

[Getting started](https://django-ithibati.readthedocs.io/en/latest/getting-started.html) explains each step.

## Links

- Documentation: <https://django-ithibati.readthedocs.io/>
- Source code and issues: <https://github.com/oliverandrich/django-ithibati>
- [Changelog](https://django-ithibati.readthedocs.io/en/latest/changelog.html)

## License

MIT. ithibati was extracted from [Sikio](https://github.com/oliverandrich/sikio).
