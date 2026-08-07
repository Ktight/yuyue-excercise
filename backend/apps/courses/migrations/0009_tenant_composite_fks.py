from django.db import migrations

from core.tenant_db_constraints import (
    add_composite_fk,
    assert_clean,
    drop_constraint,
)


def forwards(apps, schema_editor):
    assert_clean(
        schema_editor,
        label='course_bookings.schedule company mismatch',
        sql=(
            'SELECT COUNT(*) FROM course_bookings b '
            'JOIN course_schedules s ON s.id = b.schedule_id '
            'WHERE b.company_id IS DISTINCT FROM s.company_id'
        ),
    )
    add_composite_fk(
        schema_editor,
        table='course_bookings',
        name='fk_booking_schedule_same_company',
        columns=('schedule_id', 'company_id'),
        ref_table='course_schedules',
        ref_columns=('id', 'company_id'),
    )


def backwards(apps, schema_editor):
    drop_constraint(
        schema_editor,
        table='course_bookings',
        name='fk_booking_schedule_same_company',
    )


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0008_tenant_composite_keys'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
