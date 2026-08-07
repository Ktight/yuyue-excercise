from django.db import migrations

from core.tenant_db_constraints import (
    add_composite_fk,
    assert_clean,
    drop_constraint,
)


def forwards(apps, schema_editor):
    assert_clean(
        schema_editor,
        label='student_feedbacks.class_record company mismatch',
        sql=(
            'SELECT COUNT(*) FROM student_feedbacks f '
            'JOIN class_records r ON r.id = f.class_record_id '
            'WHERE f.company_id IS DISTINCT FROM r.company_id'
        ),
    )
    add_composite_fk(
        schema_editor,
        table='student_feedbacks',
        name='fk_feedback_class_record_same_company',
        columns=('class_record_id', 'company_id'),
        ref_table='class_records',
        ref_columns=('id', 'company_id'),
    )


def backwards(apps, schema_editor):
    drop_constraint(
        schema_editor,
        table='student_feedbacks',
        name='fk_feedback_class_record_same_company',
    )


class Migration(migrations.Migration):

    dependencies = [
        ('feedback', '0002_tenant_composite_keys'),
        ('training', '0008_tenant_composite_fks'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
