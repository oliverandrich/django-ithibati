# Settings

## `ITHIBATI`

`ITHIBATI` in your settings is a dict.
Each key you set overrides its default; the others keep theirs.
An unknown key raises `ImproperlyConfigured`.

```python
ITHIBATI = {
    "ORIGIN": "https://example.com",
    "RP_NAME": "Example",
    "INVITATION_DAYS": 3,
}
```

### `ORIGIN`

Default: `None`

Required. The public origin, such as `https://example.com`.
Passkeys are bound to its host, the WebAuthn relying party ID.
Links in mails and the claim link start with it.
A passkey works only on the host it was created for, so choose the host before the first account.

### `RP_NAME`

Default: `""`

The name the browser shows while it creates a passkey.
Mails call the site by it.

### `INVITATION_DAYS`

Default: `7`

How many days an invitation link works.
A link for a new address works as long.

### `INVITATIONS_PER_DAY`

Default: `20`

How many invitations one account may create in 24 hours.
Withdrawn invitations count as well.

### `ADDRESS_REQUESTS_PER_DAY`

Default: `5`

How many address changes one account may ask for in 24 hours.
Each request mails a typed address; the cache counts them.

### `CONFIRMATION_SECONDS`

Default: `300`

How long a passkey confirmation unlocks sensitive views.
In the admin, each request renews it, so it ends after this many idle seconds.
See [Sensitive views](confirmation.md).

### `RECOVERY_CODES`

Default: `12`

How many recovery codes a set holds.

### `CHALLENGE_SECONDS`

Default: `300`

How long a WebAuthn challenge stays valid.
A challenge serves one attempt.

### `BASE_TEMPLATE`

Default: `"base.html"`

The template every page extends.
It needs the blocks `title` and `content`.

## Django settings

ithibati reads these settings of Django:

| Setting | Use |
| --- | --- |
| `AUTH_USER_MODEL` | The accounts. An `EmailField` behind `USERNAME_FIELD` names them by address. |
| `LOGIN_URL` | Set it to `"ithibati:login"`. |
| `LOGIN_REDIRECT_URL` | Where a registration leads, and a sign-in or confirmation without `next`. |
| `LOGOUT_REDIRECT_URL` | Where signing out on all devices leads; without it, to `LOGIN_URL`. |
| `CSRF_HEADER_NAME` | The header that `passkeys.mjs` sends, through `{% csrf_attributes %}`. |
| `DEFAULT_FROM_EMAIL` | The sender of every mail. |
| `MAILERS` or `EMAIL_BACKEND` | Delivers the mails. |
