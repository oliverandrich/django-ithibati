from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

urlpatterns = [
    path("admin/", admin.site.urls),
    # LOGIN_REDIRECT_URL; the browser tests read the signed-in account from it.
    path("", TemplateView.as_view(template_name="home.html")),
    path("", include("ithibati.urls")),
]
