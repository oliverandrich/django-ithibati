# Deployment

## HTTPS and the origin

Browsers create and use passkeys only in a secure context.
Serve the site over HTTPS and set `ITHIBATI["ORIGIN"]` to its public origin.

A passkey belongs to the host of `ORIGIN`.
A new host makes every passkey useless, so choose the host before the first account.
Accounts that lost their passkeys sign in with a recovery code and add a new one.

## Mail

With accounts named by address, people join through mailed links.
Configure a mail server and `DEFAULT_FROM_EMAIL` before the first invitation.
`manage.py check --deploy` reports them as `ithibati.E001` when they are missing.
See [Addresses and mail](mail.md).

## Cache

ithibati counts address requests in Django's default cache.
A per-process cache, such as `LocMemCache`, counts per process.
Use a shared cache, such as the database or Redis, with several processes.

## Pruning

Expired invitations and address requests stay in the database.
Delete them on a schedule, such as hourly:

```python
from ithibati.models import AddressRequest, Invitation

Invitation.objects.expired().delete()
AddressRequest.objects.expired().delete()
```

Accepted invitations stay as the record of who invited whom.
A withdrawn invitation stops working at once; its row stays until it expires.

## Signing out everywhere

`/account/passkeys/` offers to sign out on all devices, this one included.
A person uses it after losing a device or signing in on a machine that is not theirs.

Django ties every session to the account's password field.
`login()` stores an HMAC of that field in the session, under `_auth_user_hash`.
Loading `request.user` computes the HMAC again from the stored account and compares the two.
A session whose HMAC no longer matches is flushed, and the request is anonymous.
This is how a password change signs out other devices; see Django's
[session invalidation on password change](https://docs.djangoproject.com/en/stable/topics/auth/default/#session-invalidation-on-password-change).

ithibati's accounts have no password, but the field is not empty.
It holds an unusable password: `!` followed by random characters, which no input can match.
Signing out everywhere writes a new unusable password.
The HMAC changes, so every session of the account ends at its next request.
Passkeys and recovery codes stay as they are, and the account still has no password.
The sessions need no lookup in the session store, so this works with every `SESSION_ENGINE`.

The signal `ithibati.signals.signed_out_everywhere` follows, with the account as `user`.
Connections that outlive a request, such as server-sent event streams, check no session hash.
A project closes them in a receiver of that signal.
