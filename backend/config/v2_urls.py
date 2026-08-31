"""V2 URL surface used for the V2 OpenAPI artifact."""

from django.urls import include, path


urlpatterns = [
    path("api/", include("interfaces.api.v2.urls")),
]
