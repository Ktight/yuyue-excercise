import os
from pathlib import Path

from django.apps import apps as django_apps
from django.conf import settings
from django.core import checks
from django.urls import get_resolver


PERSISTENT_APPS = {
    "apps.accounts",
    "apps.people",
    "apps.venues",
    "apps.scheduling",
    "apps.training",
}


def test_django_system_checks_are_clean() -> None:
    assert checks.run_checks() == []


def test_only_persistent_business_packages_are_django_apps() -> None:
    installed_names = {config.name for config in django_apps.get_app_configs()}

    assert PERSISTENT_APPS <= installed_names
    assert "application" not in installed_names
    assert "interfaces.api" not in installed_names


def test_session_csrf_and_drf_configuration() -> None:
    assert "django.contrib.sessions.middleware.SessionMiddleware" in settings.MIDDLEWARE
    assert "django.middleware.csrf.CsrfViewMiddleware" in settings.MIDDLEWARE
    assert "django.contrib.auth.middleware.AuthenticationMiddleware" in settings.MIDDLEWARE
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.CSRF_COOKIE_HTTPONLY is False
    assert settings.REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] == [
        "rest_framework.authentication.SessionAuthentication"
    ]


def test_selected_database_matches_environment() -> None:
    database = settings.DATABASES["default"]

    if os.environ.get("DJANGO_DATABASE_URL"):
        assert database["ENGINE"] == "django.db.backends.postgresql"
        assert str(database["NAME"]).endswith("newyoga")
        assert database["USER"] == "newyoga"
        assert database["HOST"] == "127.0.0.1"
        assert database["PORT"] == 54329
        return

    assert database["ENGINE"] == "django.db.backends.sqlite3"
    database_name = str(database["NAME"])
    if database_name.startswith("file:memorydb_"):
        assert "mode=memory" in database_name
    else:
        assert Path(database_name).resolve() == (
            settings.BASE_DIR / "db.sqlite3"
        ).resolve()


def test_api_v1_url_prefix_is_assembled_without_business_endpoints() -> None:
    patterns = {str(pattern.pattern) for pattern in get_resolver().url_patterns}

    assert "api/v1/" in patterns


def test_custom_user_model_is_configured_before_first_migration() -> None:
    assert settings.AUTH_USER_MODEL == "accounts.UserAccount"
