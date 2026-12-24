# Acting on an accepted invitation

The signal `invitation_accepted` names the new account and the invitation it came from.
A project stores its own data next to an invitation and applies it when the person joins, such as a team:

```python
from django.dispatch import receiver
from ithibati.signals import invitation_accepted


@receiver(invitation_accepted)
def join_the_team(sender, user, invitation, **kwargs):
    planned = TeamInvitation.objects.filter(invitation=invitation).first()
    if planned:
        Membership.objects.create(user=user, team=planned.team)
```

`TeamInvitation` is a model of the project with a `OneToOneField` to `ithibati.Invitation`.
The first account, from `claim`, sends the signal too.

## Errors in a receiver

The receiver runs in the transaction that creates the account.
An error undoes the registration and answers with a 500, and the invitation link stays usable.
Send mail and start tasks through `transaction.on_commit(..., robust=True)`, so they wait for the account.
An error in such a callback comes too late to undo the account.
With `robust=True` Django logs it, and the person still receives the recovery codes.
