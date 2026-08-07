"""PostgreSQL-only helpers for composite tenant foreign keys."""

from __future__ import annotations


def is_postgresql(schema_editor):
    return schema_editor.connection.vendor == 'postgresql'


def count_rows(schema_editor, sql):
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(sql)
        row = cursor.fetchone()
    return int(row[0]) if row else 0


def assert_clean(schema_editor, *, label, sql):
    if not is_postgresql(schema_editor):
        return
    bad = count_rows(schema_editor, sql)
    if bad:
        raise RuntimeError(
            f'Refusing tenant composite FK migration: {label} has {bad} mismatched rows.'
        )


def add_composite_fk(
    schema_editor,
    *,
    table,
    name,
    columns,
    ref_table,
    ref_columns,
):
    if not is_postgresql(schema_editor):
        return
    cols = ', '.join(columns)
    refs = ', '.join(ref_columns)
    schema_editor.execute(
        f'ALTER TABLE {table} '
        f'ADD CONSTRAINT {name} '
        f'FOREIGN KEY ({cols}) REFERENCES {ref_table} ({refs})'
    )


def drop_constraint(schema_editor, *, table, name):
    if not is_postgresql(schema_editor):
        return
    schema_editor.execute(
        f'ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {name}'
    )
