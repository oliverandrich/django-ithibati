# Rate limits

ithibati limits invitations and address changes per account:
`INVITATIONS_PER_DAY` and `ADDRESS_REQUESTS_PER_DAY`.
It does not limit sign-in attempts.

To limit them, wrap ithibati's views in your own URLconf, for example with
[django-ratelimit](https://github.com/jsocol/django-ratelimit).
A path listed before the include takes the request.
`{% url 'ithibati:authentication' %}` still names the same path:

```python
from django.urls import include, path
from django_ratelimit.decorators import ratelimit

from ithibati import views as ithibati_views

limited = ratelimit(key="ip", rate="10/m", method="POST")

urlpatterns = [
    path("auth/authentication/", limited(ithibati_views.authentication)),
    path("recover/", limited(ithibati_views.recover)),
    path("", include("ithibati.urls")),
]
```

The views stay importable and the URL names stay stable for this.
