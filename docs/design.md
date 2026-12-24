# Design

## Why passkeys only

Every account signs in with a passkey; every password is unusable.

- A passkey is bound to the site's host, so a look-alike site cannot use it.
- The server stores public keys only, so a leaked database holds no secret that signs in.
- Nobody chooses, reuses or resets a password.

The cost is a device that holds passkeys.
Recovery codes cover a lost device, and a passkey on a second device covers it better.

## Usernames or addresses

The user model decides how accounts are named, not a setting.
An `EmailField` behind `USERNAME_FIELD` names them by address; everything else by username.
A setting could contradict the model, and a mode that changes later leaves accounts without a name.
The mode is chosen once, before the first account.
`ithibati.E002` stops `migrate` when accounts lack the identifier `USERNAME_FIELD` names.

With addresses, the address lives in Django's `email` field.
`email_user()`, the admin and other packages find it there.

## Why invitations

ithibati has no open sign-up.
Every account joins through an invitation, and `claim` creates the first one.
An invitation link works once and expires after `INVITATION_DAYS`.
Every signed-in account may invite.
Accounts with the invitation permissions, such as superusers, see and withdraw every open one.

## How it works

- Sign-in asks for a discoverable credential without `allowCredentials`.
  The browser offers the passkeys it holds for the site, without a typed name.
- Registration requires a resident key and prefers user verification.
- All passkeys of an account share one WebAuthn user handle.
  An authenticator therefore replaces the account's passkey instead of keeping two.
- The session holds one open challenge per browser.
  A challenge serves one attempt and expires after `CHALLENGE_SECONDS`.
  An attempt that ends in a server error spends it too, unless `ATOMIC_REQUESTS` rolls the session back
  or `SESSION_ENGINE` keeps sessions in signed cookies.
- [py_webauthn](https://github.com/duo-labs/py_webauthn) verifies registrations and assertions
  against the origin and host of `ITHIBATI["ORIGIN"]`.
- `PasskeyBackend` compares the assertion's user handle with the passkey's account.
  py_webauthn does not check it.
- The last passkey of an account cannot be deleted.

## Tokens and codes

- Invitation and address tokens carry 256 bits; recovery codes carry 80 bits.
- The database stores SHA-256 digests of them only.
  At these lengths a plain digest suffices; a slow hash protects guessable secrets.
- Links carry the token after `#`, which no request, access log or `Referer` header contains.
- A recovery code works once.
  Spending the last one shows a new set, once.
- Redeeming a code locks the account row.
  Two last codes spent at once therefore agree on one new set.

## Confirmations

A session alone does not unlock security changes.
New recovery codes, a new address, and adding or deleting a passkey ask for a recent confirmation.
A passkey or a recovery code confirms; the session stores the time and the account.
A sign-in with a passkey confirms as well, since it is the same assertion.
The admin asks for one as well and renews it with each request.

## Signing out everywhere

Signing out everywhere changes the account's unusable password.
Django then refuses every session of the account, without a list of sessions.
See [Signing out everywhere](sessions.md#how-it-works).

## Scope

ithibati covers sign-in, recovery, invitations, confirmations and address changes.
It leaves out these, on purpose:

- Passwords, and sign-in by mailed links.
- Social sign-in and other identity providers.
- Limits on sign-in attempts; see [Rate limits](rate-limits.md).
- Open sign-up.

## Compatibility

ithibati supports Python 3.12 to 3.15 and Django 5.2, 6.0 and 6.1.
CI runs the suite on each Python version with SQLite, and on PostgreSQL 15 and 19.
The browser tests run the ceremonies in Chromium with a virtual authenticator.

### Public API

The public API is every name in the [API reference](api.md), the `ITHIBATI` settings,
the URL names, and the templates with their blocks and context.
Before 1.0, a minor release may break it, but from 0.2.0 on never without notice.
The minor release before announces each breaking change in the changelog.
Where the code can detect the old use, that release also emits a `DeprecationWarning`.
A patch release breaks nothing.
Dropping a Python, Django or PostgreSQL version after its upstream end of life is not a breaking change.

### Databases

ithibati supports SQLite and PostgreSQL, the databases CI tests.
MySQL, MariaDB and Oracle are not supported.
`Passkey.credential_id` is a unique `BinaryField`, which Django stores there as a BLOB.
MySQL and MariaDB index a BLOB only with a prefix length, and Oracle not at all.
The unique constraint therefore fails on them.

`RecoveryCode.redeem()` locks the account row with `select_for_update()`.
On SQLite this is a no-op; SQLite serialises writes on its own.
