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
Outside `DEBUG`, the system check `ithibati.E001` reports them when they are missing.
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

## Signing out everywhere

`/account/passkeys/` offers to sign out on all devices.
It gives the account a new unusable password, so Django refuses its other sessions.
The signal `ithibati.signals.signed_out_everywhere` follows, with the account as `user`.
A project closes its own long-lived connections there, such as server-sent event streams.
