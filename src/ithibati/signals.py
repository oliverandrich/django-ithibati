"""Signals of the app, for the project to act on."""

from django.dispatch import Signal

signed_out_everywhere = Signal()
"""Sent with `user` after every session of that account ended, such as to close its streams."""

invitation_accepted = Signal()
"""Sent with `user` and `invitation` when a person joins, inside the transaction that creates
the account. An error in a receiver undoes the registration, and the link stays usable.
"""
