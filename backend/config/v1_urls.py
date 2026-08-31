"""Frozen V1 URL surface used for the V1 OpenAPI artifact."""

from django.urls import include, path


urlpatterns = [
    path("api/v1/", include("interfaces.api.urls")),
    path("api/v1/", include("interfaces.api.scheduling.urls")),
]
