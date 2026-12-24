# API reference

## Sensitive views

```{eval-rst}
.. autodecorator:: ithibati.confirmation.confirmation_required
.. autofunction:: ithibati.confirmation.confirm
.. autofunction:: ithibati.confirmation.is_recent
.. autofunction:: ithibati.confirmation.confirm_url
```

## User model

```{eval-rst}
.. autoclass:: ithibati.validators.UsernameValidator
.. autoclass:: ithibati.validators.AddressValidator
```

## Authentication

```{eval-rst}
.. autoclass:: ithibati.backends.PasskeyBackend
.. autoclass:: ithibati.admin.AdminSite
.. autoclass:: ithibati.apps.AdminConfig
```

## Models

```{eval-rst}
.. autoclass:: ithibati.models.Passkey
.. autoclass:: ithibati.models.RecoveryCode
   :members: redeem, replace_for
.. autoclass:: ithibati.models.Invitation
   :members: issue, find
.. autoclass:: ithibati.models.InvitationQuerySet
   :members: usable, expired
.. autoclass:: ithibati.models.AddressRequest
.. autoclass:: ithibati.models.AddressRequestQuerySet
   :members: usable, expired
```

## Mail

```{eval-rst}
.. autofunction:: ithibati.mail.send
```

## Template tags

Load them with `{% load ithibati %}`.

```{eval-rst}
.. autofunction:: ithibati.templatetags.ithibati.csrf_attributes
```

## Signals

```{eval-rst}
.. autodata:: ithibati.signals.signed_out_everywhere
   :annotation:
.. autodata:: ithibati.signals.invitation_accepted
   :annotation:
```

## Testing

```{eval-rst}
.. autoclass:: ithibati.testing.SoftAuthenticator
   :members: create, get
.. autofunction:: ithibati.testing.enrol
.. autofunction:: ithibati.testing.sign_in_confirmed
```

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
