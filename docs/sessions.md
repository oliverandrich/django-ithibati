# Signing out everywhere

`/account/passkeys/` offers to sign out on all devices, this one included.
A person uses it after losing a device or signing in on a machine that is not theirs.
Passkeys and recovery codes stay as they are.
The request then leads to `LOGOUT_REDIRECT_URL`, or to `LOGIN_URL` without it.

Every session of the account ends at its next request.
This works with every `SESSION_ENGINE`.

## Closing open connections

A connection that outlives a request, such as a server-sent event stream, checks no session.
The signal `signed_out_everywhere` names the account, so a receiver can close its connections.
With [django-pg-sse](https://django-pg-sse.readthedocs.io/):

```python
from django.dispatch import receiver
from django_pg_sse import close_streams
from ithibati.signals import signed_out_everywhere


@receiver(signed_out_everywhere)
def close_the_account_s_streams(sender, user, **kwargs):
    close_streams(user=user)
```

## How it works

Django stores an HMAC of the account's password field in each session.
It compares the two when a request loads `request.user`, and flushes a session that no longer matches.
A password change signs out other devices this way; see Django's
[session invalidation on password change](https://docs.djangoproject.com/en/stable/topics/auth/default/#session-invalidation-on-password-change).

ithibati's accounts hold an unusable password: `!` followed by random characters, which no input can match.
Signing out everywhere writes a new one, so the HMAC of every session is out of date.
