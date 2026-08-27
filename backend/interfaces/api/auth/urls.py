from django.urls import path

from .views import CredentialsView, SessionView


app_name = "auth"

urlpatterns = [
    path("session", SessionView.as_view(), name="session"),
    path("credentials", CredentialsView.as_view(), name="credentials"),
]

