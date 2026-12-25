"""A recent confirmation with a passkey or a recovery code, which sensitive actions require."""

from functools import wraps
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from ithibati import conf

KEY = "ithibati.confirmed"


def confirm(request: HttpRequest, key: str = KEY, user=None) -> None:
    """Records a confirmation of `user`, by default the request's account, under `key`."""

    # Bound to the account, so a session that changes hands carries no confirmation along.
    # As text, since the session's JSON takes no UUID.
    pk = str((user or request.user).pk)
    request.session[key] = {"user": pk, "at": timezone.now().timestamp()}


def is_recent(request: HttpRequest, key: str = KEY) -> bool:
    """Whether `request` holds a confirmation of its account within the window, under `key`.

    A project can record a confirmation of its own under another key, for one purpose.
    Every key uses the window of ITHIBATI["CONFIRMATION_SECONDS"].
    """

    stored = request.session.get(key)
    # Sessions from ithibati 0.1.2 and earlier hold a number.
    if not stored or str(stored["user"]) != str(request.user.pk):
        return False

    age = timezone.now().timestamp() - stored["at"]
    return 0 <= age <= conf.confirmation_window().total_seconds()


def confirm_url(next_url: str) -> str:
    """The confirm page, which returns to `next_url` after the confirmation."""

    return f"{reverse('ithibati:confirm')}?{urlencode({'next': next_url}, safe='/')}"


def confirmation_required(view):
    """Requires a sign-in and a confirmation within ITHIBATI["CONFIRMATION_SECONDS"].

    Without one, the request goes to the confirm page and comes back afterwards.
    """

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_recent(request):
            return redirect(confirm_url(request.get_full_path()))
        return view(request, *args, **kwargs)

    return wrapper
