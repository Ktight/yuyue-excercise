from django.db import migrations

from core.tenant_db_constraints import (
    add_composite_fk,
    assert_clean,
    drop_constraint,
)


def forwards(apps, schema_editor):
    assert_clean(
        schema_editor,
        label='attendances.booking company mismatch',
        sql=(
            'SELECT COUNT(*) FROM attendances a '
            'JOIN course_bookings b ON b.id = a.booking_id '
            'WHERE a.company_id IS DISTINCT FROM b.company_id'
        ),
    )
    assert_clean(
        schema_editor,
        label='attendances.schedule company mismatch',
        sql=(
            'SELECT COUNT(*) FROM attendances a '
            'JOIN course_schedules s ON s.id = a.schedule_id '
            'WHERE a.company_id IS DISTINCT FROM s.company_id'
        ),
    )
    add_composite_fk(
        schema_editor,
        table='attendances',
        name='fk_attendance_booking_same_company',
        columns=('booking_id', 'company_id'),
        ref_table='course_bookings',
        ref_columns=('id', 'company_id'),
    )
    add_composite_fk(
        schema_editor,
        table='attendances',
        name='fk_attendance_schedule_same_company',
        columns=('schedule_id', 'company_id'),
        ref_table='course_schedules',
        ref_columns=('id', 'company_id'),
    )


def backwards(apps, schema_editor):
    drop_constraint(
        schema_editor,
        table='attendances',
        name='fk_attendance_schedule_same_company',
    )
    drop_constraint(
        schema_editor,
        table='attendances',
        name='fk_attendance_booking_same_company',
    )


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0004_tenant_composite_keys'),
        ('courses', '0009_tenant_composite_fks'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
