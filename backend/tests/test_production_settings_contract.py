import os
from pathlib import Path
import runpy
import subprocess
import sys


BACKEND_ROOT = Path(__file__).resolve().parents[1]
VALID_ENV = {
    "DJANGO_SETTINGS_MODULE": "config.settings.prod",
    "DJANGO_SECRET_KEY": "production-contract-Vk9!Q2m#L7s@X4p$N8c%R5t^B1y&F6u*D3z-H0w",
    "DJANGO_ALLOWED_HOSTS": "api.example.test",
    "DJANGO_CSRF_TRUSTED_ORIGINS": "https://app.example.test",
    "DJANGO_CORS_ALLOWED_ORIGINS": "https://app.example.test",
    "DJANGO_DATABASE_URL": "postgresql://newyoga:secret@postgres:5432/newyoga",
}


def _settings_process(*, overrides: dict[str, str | None] | None = None):
    environment = os.environ.copy()
    environment.update(VALID_ENV)
    for name, value in (overrides or {}).items():
        if value is None:
            environment.pop(name, None)
        else:
            environment[name] = value
    return subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from django.conf import settings;"
                "print(settings.DEBUG);"
                "print(settings.DATABASES['default']['ENGINE']);"
                "print(settings.ALLOWED_HOSTS);"
                "print(settings.CORS_ALLOWED_ORIGINS)"
            ),
        ],
        cwd=BACKEND_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )


def test_production_settings_are_fail_closed_and_use_postgresql():
    result = _settings_process()

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "False",
        "django.db.backends.postgresql",
        "['api.example.test']",
        "['https://app.example.test']",
    ]


def test_production_settings_reject_a_missing_secret():
    result = _settings_process(overrides={"DJANGO_SECRET_KEY": ""})

    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY" in result.stderr


def test_production_settings_reject_sqlite():
    result = _settings_process(
        overrides={"DJANGO_DATABASE_URL": "sqlite:///backend/db.sqlite3"}
    )

    assert result.returncode != 0
    assert "Production requires a PostgreSQL" in result.stderr


def test_production_settings_reject_wildcard_hosts():
    result = _settings_process(overrides={"DJANGO_ALLOWED_HOSTS": "*"})

    assert result.returncode != 0
    assert "DJANGO_ALLOWED_HOSTS" in result.stderr


def test_gunicorn_configuration_has_bounded_production_defaults(monkeypatch):
    for name in (
        "GUNICORN_WORKERS",
        "GUNICORN_THREADS",
        "GUNICORN_TIMEOUT",
        "GUNICORN_GRACEFUL_TIMEOUT",
        "GUNICORN_KEEPALIVE",
    ):
        monkeypatch.delenv(name, raising=False)

    config = runpy.run_path(BACKEND_ROOT / "gunicorn.conf.py")

    assert config["bind"] == "0.0.0.0:8000"
    assert config["workers"] == 3
    assert config["threads"] == 2
    assert config["worker_class"] == "gthread"
    assert config["timeout"] == 30


def test_gunicorn_configuration_rejects_unbounded_worker_counts(monkeypatch):
    monkeypatch.setenv("GUNICORN_WORKERS", "33")

    try:
        runpy.run_path(BACKEND_ROOT / "gunicorn.conf.py")
    except RuntimeError as error:
        assert str(error) == "GUNICORN_WORKERS must be between 1 and 32."
    else:
        raise AssertionError("Expected an invalid worker count to be rejected.")
