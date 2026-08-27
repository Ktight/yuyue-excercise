from pathlib import Path

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from config.database import build_database_config


POSTGRESQL_URL = (
    "postgresql://newyoga:newyoga-local@127.0.0.1:54329/newyoga"
)


def test_database_config_defaults_to_project_local_sqlite() -> None:
    sqlite_path = Path("backend/db.sqlite3")

    config = build_database_config(database_url=None, sqlite_path=sqlite_path)

    assert config == {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": sqlite_path,
    }


def test_database_config_accepts_local_postgresql_url() -> None:
    config = build_database_config(
        database_url=POSTGRESQL_URL,
        sqlite_path=Path("unused.sqlite3"),
    )

    assert config["ENGINE"] == "django.db.backends.postgresql"
    assert config["NAME"] == "newyoga"
    assert config["USER"] == "newyoga"
    assert config["HOST"] == "127.0.0.1"
    assert config["PORT"] == 54329


@pytest.mark.django_db
def test_all_declared_migrations_are_applied() -> None:
    executor = MigrationExecutor(connection)
    declared_leaves = set(executor.loader.graph.leaf_nodes())
    applied = set(executor.loader.applied_migrations)

    assert declared_leaves <= applied


@pytest.mark.django_db
def test_postgresql_validation_server_uses_fixed_major_version() -> None:
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL-only validation")

    with connection.cursor() as cursor:
        cursor.execute("SHOW server_version_num")
        version_number = int(cursor.fetchone()[0])

    assert 160000 <= version_number < 170000
