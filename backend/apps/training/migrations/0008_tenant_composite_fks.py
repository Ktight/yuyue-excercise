from django.db import migrations

from core.tenant_db_constraints import (
    add_composite_fk,
    assert_clean,
    drop_constraint,
)


def forwards(apps, schema_editor):
    assert_clean(
        schema_editor,
        label='class_records.attendance company mismatch',
        sql=(
            'SELECT COUNT(*) FROM class_records r '
            'JOIN attendances a ON a.id = r.attendance_id '
            'WHERE r.attendance_id IS NOT NULL '
            'AND r.company_id IS DISTINCT FROM a.company_id'
        ),
    )
    assert_clean(
        schema_editor,
        label='class_records.schedule company mismatch',
        sql=(
            'SELECT COUNT(*) FROM class_records r '
            'JOIN course_schedules s ON s.id = r.schedule_id '
            'WHERE r.schedule_id IS NOT NULL '
            'AND r.company_id IS DISTINCT FROM s.company_id'
        ),
    )
    assert_clean(
        schema_editor,
        label='class_records.plan company mismatch',
        sql=(
            'SELECT COUNT(*) FROM class_records r '
            'JOIN training_plans p ON p.id = r.plan_id '
            'WHERE r.plan_id IS NOT NULL '
            'AND r.company_id IS DISTINCT FROM p.company_id'
        ),
    )
    add_composite_fk(
        schema_editor,
        table='class_records',
        name='fk_class_record_attendance_same_company',
        columns=('attendance_id', 'company_id'),
        ref_table='attendances',
        ref_columns=('id', 'company_id'),
    )
    add_composite_fk(
        schema_editor,
        table='class_records',
        name='fk_class_record_schedule_same_company',
        columns=('schedule_id', 'company_id'),
        ref_table='course_schedules',
        ref_columns=('id', 'company_id'),
    )
    add_composite_fk(
        schema_editor,
        table='class_records',
        name='fk_class_record_plan_same_company',
        columns=('plan_id', 'company_id'),
        ref_table='training_plans',
        ref_columns=('id', 'company_id'),
    )


def backwards(apps, schema_editor):
    for name in (
        'fk_class_record_plan_same_company',
        'fk_class_record_schedule_same_company',
        'fk_class_record_attendance_same_company',
    ):
        drop_constraint(schema_editor, table='class_records', name=name)


class Migration(migrations.Migration):

    dependencies = [
        ('training', '0007_tenant_composite_keys'),
        ('attendance', '0005_tenant_composite_fks'),
        ('courses', '0009_tenant_composite_fks'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
