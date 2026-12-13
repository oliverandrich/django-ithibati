from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.staticfiles.views import serve
from django.urls import include, path
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

urlpatterns = [
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("", include("ithibati.urls")),
    # runserver --nostatic leaves static files to this view: never cached, so an edited
    # script reaches the browser on the next load instead of a stale copy.
    *static(settings.STATIC_URL, view=never_cache(serve)),
]
