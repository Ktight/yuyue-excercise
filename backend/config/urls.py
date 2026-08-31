"""Root URL configuration."""

from django.urls import include, path


urlpatterns = [
    path("api/", include("interfaces.api.v2.urls")),
    path("api/v1/", include("interfaces.api.urls")),
    path("api/v1/", include("interfaces.api.scheduling.urls")),
]
