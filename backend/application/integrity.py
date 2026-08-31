"""Narrow database-integrity classification shared by command modules."""

from django.db import IntegrityError


def matches_constraint(
    error: IntegrityError,
    *,
    postgres_names: set[str],
    sqlite_messages: set[str],
) -> bool:
    """Match only the unique constraint a command promises to translate."""

    cause = error.__cause__
    diagnostics = getattr(cause, "diag", None)
    constraint_name = getattr(diagnostics, "constraint_name", None)
    if constraint_name is not None:
        return constraint_name in postgres_names
    return str(cause or error) in sqlite_messages
