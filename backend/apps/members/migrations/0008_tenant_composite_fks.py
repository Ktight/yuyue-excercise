from django.db import migrations

from core.tenant_db_constraints import (
    add_composite_fk,
    assert_clean,
    drop_constraint,
)


def forwards(apps, schema_editor):
    assert_clean(
        schema_editor,
        label='membership_transactions.profile company mismatch',
        sql=(
            'SELECT COUNT(*) FROM membership_transactions t '
            'JOIN student_profiles p ON p.id = t.profile_id '
            'WHERE t.company_id IS DISTINCT FROM p.company_id'
        ),
    )
    add_composite_fk(
        schema_editor,
        table='membership_transactions',
        name='fk_membership_tx_profile_same_company',
        columns=('profile_id', 'company_id'),
        ref_table='student_profiles',
        ref_columns=('id', 'company_id'),
    )


def backwards(apps, schema_editor):
    drop_constraint(
        schema_editor,
        table='membership_transactions',
        name='fk_membership_tx_profile_same_company',
    )


class Migration(migrations.Migration):

    dependencies = [
        ('members', '0007_tenant_composite_keys'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
