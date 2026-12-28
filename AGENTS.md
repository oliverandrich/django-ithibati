# AGENTS.md

Guidance for coding agents and contributors. Development setup and commit conventions are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## What this project is

`django-ithibati` gives a Django project passkey-only accounts.
It covers sign-in, recovery codes, invitations, a confirmation for sensitive views and the admin, and address changes by mail.
Every password is unusable. The import name and the app label are `ithibati`.

## Package layout

```
src/ithibati/
├── conf.py          # the ITHIBATI setting and its defaults
├── backends.py      # PasskeyBackend: authenticate() with a credential and a challenge
├── models.py        # Passkey, RecoveryCode, Invitation, AddressRequest
├── views.py         # pages and the JSON endpoints of the ceremonies
├── confirmation.py  # confirmation_required and the session's confirmation
├── address.py       # address changes confirmed by a mailed link
├── mail.py          # send(): mails rendered from templates a project overrides
│                    # templates/ithibati/email/base.html frames every HTML mail
├── admin.py         # AdminSite: passkey sign-in and a fresh confirmation
├── checks.py        # E001: addressed accounts need mail; E002: every account has its identifier
├── validators.py    # UsernameValidator, optional; AddressValidator, applied to every new address
├── templatetags/    # {% csrf_attributes %} for passkeys.mjs
├── testing.py       # SoftAuthenticator, enrol(), sign_in_confirmed() for a project's tests
├── static/ithibati/
│   ├── ithibati.css  # the pages' look: custom properties, light-dark(), rules in :where()
│   ├── codes.mjs     # a recovery code list: its copy button and the lock on Continue
│   ├── ithibati.mjs  # the entry the templates load; a MutationObserver mounts and unmounts passkeys.mjs
│   └── passkeys.mjs  # the browser half of the ceremonies
└── management/commands/claim.py   # an invitation for the first account
```

## Invariants

- ithibati takes everything project-specific from `ITHIBATI` and from `AUTH_USER_MODEL`.
- The user model decides the identifier: an `EmailField` behind `USERNAME_FIELD` means addresses.
  `conf.identifier()` reads it; no setting names the mode.
  The field's validators and uniqueness check a new identifier, through `forms.account_form()`.
  That form is built per call, since a project may choose `USERNAME_FIELD` at setup.
  `checks.check_identifiers` (`ithibati.E002`, tagged database) refuses accounts without one.
- Challenges live in the session; `_take_challenge()` removes one before it is checked, so it serves once.
  It saves the session at once, because Django saves none for a 500.
- `registration()` sends `invitation_accepted` inside the transaction that creates the account.
  `login()` follows after it, so a project's sign-in receivers cannot undo the account.
- `passkeys.mjs` reads no cookie and no meta tag.
  It sends the header and token that `{% csrf_attributes %}` renders onto its element.
  The tag follows `CSRF_HEADER_NAME` and works with `CSRF_USE_SESSIONS`.
- Templates load their tag libraries; a project need not add builtins.
- Every list of recovery codes renders through `_codes.html`, which carries the copy button.
  With `continue_url` it also renders Continue, which `codes.mjs` locks through `aria-disabled`.
  Copying, a refused clipboard or the button `[data-codes-saved]` unlocks it.
  Without a clipboard nothing locks, so a page without JavaScript keeps working.
- Page templates use only `ithibati-*` classes that `ithibati.css` defines; `tests/test_templates.py` checks it.
  Each page includes `ithibati/_assets.html`, which loads the stylesheet and `ithibati.mjs`.
- `ithibati.css` changes no colour scheme itself. `light-dark()` follows the project's `color-scheme`.
  The defaults sit on `:where(:root)`, so a project's `:root` or `.ithibati` overrides them.
- `ithibati.mjs` follows the DOM, not a library's events: htmx 4 fires no `htmx:load`.
  An element that leaves the page unmounts, which aborts a pending autofill request.
- The mount functions of `passkeys.mjs` mount each element once, so a project may also mount them.
- An autofill attempt (conditional mediation) shows no message for `NotAllowedError` or `NotSupportedError`.
  It shows none either when its options do not arrive, since nobody pressed anything yet.
  Other errors, and every error after a pressed button, show one.
- The sign-in button is disabled in the template; `mountSignIn()` enables it.
  It waits for the answer to the autofill options, whose challenge would replace the button's.
- `postJson()` in `passkeys.mjs` never throws: without a JSON answer it returns `failed`.
- Views whose answers carry recovery codes or an invitation link use `never_cache`.
- `checks._default_backend()` picks the mail backend as Django does.
  It reads `MAILERS` when a project sets it, else `EMAIL_BACKEND`.

## Docs

`docs/` builds with [Zensical](https://zensical.org) on Read the Docs.
`nav` in `zensical.toml` groups the pages into Guides, Reference and Project; add a new page there.
`docs/index.md` includes the README.
The README stays a short entry: features, quickstart, links. Details belong in a guide.
Its links point to Read the Docs, so they work on GitHub and PyPI.
`docs/changelog.md` includes CHANGELOG.md.
`docs/api.md` lists the public API for mkdocstrings; add a new public name there.
A class shows its docstring alone; the option `members` names the methods to show.
mkdocstrings reads the source without importing it.
Document an attribute with a string below it, since mkdocstrings ignores `#:` comments.
`docs/settings.md` lists every `ITHIBATI` key; `tests/test_docs.py` fails when one is missing.
`tests/test_docs.py` also fails when a module or a name of `api.md` lacks a docstring.
`mise run build-docs` builds with `--strict`, as the CI job does.
`mise run serve-docs` rebuilds on change.

A guide in `docs/` follows these rules, as in django-pg-sse:

- A section shows the use first; limits and errors follow.
- Common cases come first; edge cases close the guide. A rare edge case gets no complex recipe.
- Reasons and internals belong at the end of a guide or in `design.md`.
- Each sentence answers a question the reader has at that point.
- A promise names its condition in the same sentence, and every term is unambiguous.

## Supported versions

Python 3.12 to 3.15 and Django 5.2, 6.0 and 6.1, as `tox.ini` lists them.
Code must not use syntax or APIs newer than the oldest of each.

## Checks

Run ruff and ty through `uv run` or `mise run check`, never bare.
A bare `ruff` or `ty` resolves through `PATH` and can be another version than `uv.lock` pins.
Types come from django-stubs; ty runs without a Django plugin.
django-stubs omits `USERNAME_FIELD` on `AbstractBaseUser`, so package code reads it through `conf.username_field()`.

## Tests

`tests/` is a small Django project: settings, URLs, a base template and `tests.testapp`.
`testapp.User` keeps `username` and `email`, both unique and nullable, as a model chosen at setup does.
`tests.accounts.addressed()` patches `USERNAME_FIELD` to `email`; `AddressedTests` does so for a class.
`tests.accounts.account()` makes an account with an identifier, since model_bakery leaves nullable fields empty.
The suite runs on SQLite in memory; `DATABASE=postgres` selects PostgreSQL.
The concurrent recovery test needs row locks and runs on PostgreSQL only.
`passkeys.test.mjs` runs in node's own test runner, without npm packages.
Browser tests carry the marker `browser`; `mise run test` leaves them out, `mise run test-browser` runs them.
They subclass `tests.browser.BrowserTestCase`: Chromium through Playwright, with a virtual authenticator.
`holds_passkey_of(user)` puts a passkey from `ithibati.testing.enrol` into that authenticator.
The home page at `/` names the signed-in account; `signed_in_as()` reads it.
Set `ITHIBATI` inside a test or `setUp`, not as a decorator: the class sets `ORIGIN` to the live server.
pytest imports the installed package, not `src/`: editable after `uv sync`, the built wheel under tox.
`tests/test_package.py` therefore fails when the wheel lacks `passkeys.mjs` or `django.mo`.
The compiled catalogue is tracked; the test compares it with `django.po` and the code's texts.
