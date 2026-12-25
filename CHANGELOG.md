# Changelog

## 0.3.0 (2026-12-25)

### 🚀 Features
- **The signal `invitation_accepted` names the account and the invitation when a person joins.**
  A receiver runs in the transaction that creates the account, and its error undoes the registration.

### 🐛 Bug Fixes
- **A passkey challenge is spent even when the request ends in a 500.**
  Django saves no session then, so the same credential could be sent again until the challenge expired.

## 0.2.0 (2026-12-22)

### 💥 Breaking Changes
- **Deleting a passkey needs a recent confirmation, like adding one.**
  A stolen session could delete every passkey but the last.
  Without a confirmation, the request leads to the confirm page and back to the list of passkeys.
- **The migration `0004_invitation_withdrawn_at` adds a field to `Invitation`.**
  Run `migrate` after the update.

### 🐛 Bug Fixes
- **Accounts with a UUID as primary key can sign in and confirm.**
  The session took no UUID, so both ended in an error.
- **Signing out on all devices leads to `LOGIN_URL` when `LOGOUT_REDIRECT_URL` is not set.**
  It answered with a 500 after the sessions had ended.
- **`ithibati.E002` skips databases that a router keeps the user model out of.**
  `migrate --database` failed there for lack of the table.
- **Withdrawn invitations count towards `INVITATIONS_PER_DAY`.**
  Withdrawing deleted the row, so the limit could be passed.
  The row now stays until it expires, with the new field `Invitation.withdrawn_at`.
- **A malformed passkey credential or JSON body gets a 400.**
  Some of them ended in a 500, also without a sign-in.
- **New recovery codes replace the old ones in one transaction.**
  An error in between left the account without codes, and two requests at once could leave two sets.
- **A pressed passkey button shows a message when the server cannot be reached.**
  The same holds for an answer that is no JSON, such as Django's CSRF page,
  and for a browser without the passkey API.
- **The sign-in button is disabled until a press works.**
  A press before the script ran did nothing. One before the autofill options arrived could end in
  "This passkey was not accepted".
- **A new address is stored without the spaces around it.**
  A registration ignores them as well when it compares the address with the invitation's.
- **The link from the sign-in page to the recovery page keeps `next`.**
- **Pages with recovery codes or an invitation link send `Cache-Control: no-store`.**

### 📚 Documentation
- **The docs sidebar has a Home entry that leads back to the start page.**
  Its third group is called Project instead of Background.
- **The guides show the use first and move reasons and internals to the end.**
  "Signing out everywhere" is a guide of its own, with a receiver for its signal.
- **The design page says what counts as public API and how breaking changes are announced.**

## 0.1.2 (2026-12-13)

- `ithibati.E001` is a deploy check, like Django's `mail.E001`.
  It stopped every test run of a project whose accounts are named by address.

## 0.1.1 (2026-12-13)

- `ithibati.mjs` imports `codes.mjs` by its hashed name when a storage rewrites module imports.
  The word `import` in a comment above made Django's rewrite skip the statement.

## 0.1.0 (2026-12-13)

- First version, extracted from Sikio.
- Neutral templates styled by `ithibati.css`; `ithibati.mjs` mounts the passkey script.
- A copy button beside every list of recovery codes.
- After new recovery codes, Continue stays locked until they are copied or marked as saved.
- Every HTML mail extends `ithibati/email/base.html`, so a project replaces the frame once.
- Documentation on Read the Docs: guides, the settings, the API and the design.
- The user model decides how accounts are named: an `EmailField` behind `USERNAME_FIELD` means addresses.
- `ithibati.E002` stops `migrate` when accounts lack the identifier `USERNAME_FIELD` names.
- A sign-in with a passkey counts as a confirmation; a sign-in with a recovery code does not.
