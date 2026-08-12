"""Version 1 API URL assembly."""

from django.urls import include, path


urlpatterns = [
    path("auth/", include("interfaces.api.auth.urls")),
    path("accounts/", include("interfaces.api.accounts.urls")),
    path("", include("interfaces.api.people.urls")),
    path("", include("interfaces.api.venues.urls")),
    path("", include("interfaces.api.training.urls")),
]
