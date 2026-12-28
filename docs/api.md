# API reference

## Sensitive views

::: ithibati.confirmation.confirmation_required

::: ithibati.confirmation.confirm

::: ithibati.confirmation.is_recent

::: ithibati.confirmation.confirm_url

## User model

::: ithibati.validators.UsernameValidator

::: ithibati.validators.AddressValidator

## Authentication

::: ithibati.backends.PasskeyBackend

::: ithibati.admin.AdminSite

::: ithibati.apps.AdminConfig

## Models

::: ithibati.models.Passkey

::: ithibati.models.RecoveryCode
    options:
      members: [redeem, replace_for]

::: ithibati.models.Invitation
    options:
      members: [issue, find]

::: ithibati.models.InvitationQuerySet
    options:
      members: [usable, expired]

::: ithibati.models.AddressRequest

::: ithibati.models.AddressRequestQuerySet
    options:
      members: [usable, expired]

## Mail

::: ithibati.mail.send

## Template tags

Load them with `{% load ithibati %}`.

::: ithibati.templatetags.ithibati.csrf_attributes

## Signals

::: ithibati.signals.signed_out_everywhere

::: ithibati.signals.invitation_accepted

## Testing

::: ithibati.testing.SoftAuthenticator
    options:
      members: [create, get]

::: ithibati.testing.enrol

::: ithibati.testing.sign_in_confirmed

## System checks

`ithibati.E001`
: A deploy check, outside `DEBUG`, for accounts named by address: the mail backend keeps mail
  on the machine, or `DEFAULT_FROM_EMAIL` is Django's default. Nobody could join.

`ithibati.E002`
: Accounts lack the identifier that `USERNAME_FIELD` names, so the mode changed after they
  existed. Django runs this check in commands that use the database, such as `migrate`.
  It waits while migrations are pending, so a migration may still fill the identifier.

## Management command

`manage.py claim`
: Prints an invitation link for the first account, which becomes a superuser.
  A new claim replaces an earlier unused one. It refuses once an account exists.
