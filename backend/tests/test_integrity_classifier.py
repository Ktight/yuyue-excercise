import sqlite3

from django.db import IntegrityError

from application.integrity import matches_constraint


def _sqlite_error(message: str) -> IntegrityError:
    error = IntegrityError(message)
    error.__cause__ = sqlite3.IntegrityError(message)
    return error


def test_integrity_classifier_only_accepts_the_declared_sqlite_constraint():
    expected = "UNIQUE constraint failed: accounts_useraccount.mobile"
    assert matches_constraint(
        _sqlite_error(expected),
        postgres_names={"accounts_useraccount_mobile_key"},
        sqlite_messages={expected},
    )
    assert not matches_constraint(
        _sqlite_error("CHECK constraint failed: accounts_role_tenant_scope_valid"),
        postgres_names={"accounts_useraccount_mobile_key"},
        sqlite_messages={expected},
    )
