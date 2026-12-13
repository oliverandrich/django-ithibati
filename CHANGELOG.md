# Changelog

## Unreleased

- First version, extracted from Sikio.
- Neutral templates styled by `ithibati.css`; `ithibati.mjs` mounts the passkey script.
- A copy button beside every list of recovery codes.
- After new recovery codes, Continue stays locked until they are copied or marked as saved.
- Every HTML mail extends `ithibati/email/base.html`, so a project replaces the frame once.
- The user model decides how accounts are named: an `EmailField` behind `USERNAME_FIELD` means addresses.
- `ithibati.E002` stops `migrate` when accounts lack the identifier `USERNAME_FIELD` names.
