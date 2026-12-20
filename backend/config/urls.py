from django.contrib import admin
from django.urls import include, path, re_path

from .views import frontend

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
    path("api/", include("labs.urls")),
    path("api/", include("issues.urls")),
    # Every other address belongs to React.
    re_path(r"^(?!(?:api|admin|static|assets)(?:/|$))", frontend),
]
