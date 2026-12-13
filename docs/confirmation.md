# Sensitive views

## `confirmation_required`

A session alone does not unlock every view.
`confirmation_required` asks for a passkey confirmation from the last `CONFIRMATION_SECONDS`:

```python
from ithibati.confirmation import confirmation_required


@confirmation_required
def delete_account(request):
    ...
```

Without one, the request goes to the confirm page and returns afterwards.
The decorator also requires a sign-in, as `login_required` does.
ithibati's own pages use it for new recovery codes and a new address.
Adding a passkey asks for a confirmation too.

## Confirmations of your own

`confirm()` and `is_recent()` take a session key.
A project can keep a confirmation of its own under another key, with a shorter window:

```python
from ithibati.confirmation import confirm, is_recent

if not is_recent(request, key="myapp.payout"):
    ...
```

A confirmation names its account.
A session that changes hands carries none along.

## The admin

`ithibati.apps.AdminConfig` replaces `django.contrib.admin` in `INSTALLED_APPS`.
Its admin site has no password form.
Staff sign in on ithibati's sign-in page and then confirm with a passkey.
Each admin request renews the confirmation, so it ends after `CONFIRMATION_SECONDS` idle.
