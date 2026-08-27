"""Database configuration shared by Django settings and smoke tests."""

from pathlib import Path

import environ


def build_database_config(
    *, database_url: str | None, sqlite_path: Path
) -> dict[str, object]:
    """Select PostgreSQL by URL, otherwise use the project-local SQLite file."""
    if database_url:
        return environ.Env.db_url_config(database_url)

    return {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": sqlite_path,
    }
