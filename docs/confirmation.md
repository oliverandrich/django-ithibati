# Sensitive views

A sign-in opens a session, and Django keeps it for two weeks by default.
Whoever holds that session acts as the account: a stolen cookie, a borrowed laptop, an unlocked phone.
For most pages that is the point of a session.
A few actions should need more: whatever takes over an account, locks its owner out or cannot be undone.

`confirmation_required` adds that step.
A view with it asks for the account's passkey again, unless the session confirmed one within
`CONFIRMATION_SECONDS`, five minutes by default.
The holder of a stolen session has no passkey, so these views stay closed to them.

The decorator is optional.
Views without it stay as `login_required` leaves them; a project marks only the views that need it.

## Using it

```python
from ithibati.confirmation import confirmation_required


@confirmation_required
def delete_account(request): ...
```

The decorator also requires a sign-in, as `login_required` does.
For a class-based view, wrap it with `method_decorator(confirmation_required, name="dispatch")`.

Good candidates:

- Deleting the account or its data.
- Changing how the account signs in or where its mail goes.
- Creating API tokens or connecting other applications.
- Exporting personal data.

Reading pages rarely needs it.

## What the person sees

1. A request without a recent confirmation goes to the confirm page, with the view's URL in `next`.
2. The browser asks for a passkey. Only a passkey of the signed-in account counts.
3. A person without the device enters a recovery code instead.
4. The session records the account and the time, and the request goes back to `next`.
5. Other sensitive views pass without asking until `CONFIRMATION_SECONDS` have passed.

A sign-in with a passkey counts as a confirmation, since the confirm page asks for the same.
Sensitive views right after it pass without a second prompt.
A sign-in with a recovery code does not count.
Sensitive views then ask for a passkey or a second code.
A person who holds the list of codes therefore passes them; keep the list as safe as a passkey.

## In ithibati

ithibati's own pages use the decorator for new recovery codes and a new address.
Adding and deleting a passkey ask for a confirmation too.
After the confirmation, deleting starts again from the list of passkeys.
The JSON endpoint for adding answers 403 with the confirm page's URL, and the script goes there.

The admin site of `ithibati.apps.AdminConfig` needs a confirmation for every page.
Each admin request renews it, so it ends after `CONFIRMATION_SECONDS` without a request.
Staff sign in on ithibati's sign-in page; the admin has no password form.
A passkey sign-in opens the admin at once; after a recovery code it asks for a passkey or a code.

## Confirmations of your own

`confirm()` and `is_recent()` take a session key, `ithibati.confirmed` by default.
A project can record a confirmation under a key of its own, for one purpose only.
`confirmation_required` and ithibati's pages ignore it.
Both keys use the window of `CONFIRMATION_SECONDS`.

```python
from ithibati.confirmation import confirm, is_recent

# After a check of the project's own, such as a fresh sign-in through a given link:
confirm(request, key="myapp.connect")

# In the view that needs it:
if not (is_recent(request) or is_recent(request, key="myapp.connect")):
    ...
```

A confirmation names its account.
A session that changes hands carries none along.
