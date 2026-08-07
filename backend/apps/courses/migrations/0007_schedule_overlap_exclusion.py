from django.db import migrations


ROOM_CONSTRAINT = """
ALTER TABLE course_schedules
ADD CONSTRAINT exclude_overlapping_room_schedule
EXCLUDE USING gist (
    room_id WITH =,
    tsrange(
        timestamp(course_date, start_time),
        timestamp(course_date, end_time),
        '[)'
    ) WITH &&
) WHERE (status = 'published');
"""

TRAINER_CONSTRAINT = """
ALTER TABLE course_schedules
ADD CONSTRAINT exclude_overlapping_trainer_schedule
EXCLUDE USING gist (
    trainer_id WITH =,
    tsrange(
        timestamp(course_date, start_time),
        timestamp(course_date, end_time),
        '[)'
    ) WITH &&
) WHERE (status = 'published');
"""


def add_postgresql_overlap_constraints(apps, schema_editor):
    if schema_editor.connection.vendor != 'postgresql':
        return
    schema_editor.execute('CREATE EXTENSION IF NOT EXISTS btree_gist')
    schema_editor.execute(ROOM_CONSTRAINT)
    schema_editor.execute(TRAINER_CONSTRAINT)


def drop_postgresql_overlap_constraints(apps, schema_editor):
    if schema_editor.connection.vendor != 'postgresql':
        return
    schema_editor.execute(
        'ALTER TABLE course_schedules '
        'DROP CONSTRAINT IF EXISTS exclude_overlapping_trainer_schedule'
    )
    schema_editor.execute(
        'ALTER TABLE course_schedules '
        'DROP CONSTRAINT IF EXISTS exclude_overlapping_room_schedule'
    )


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0005_courseschedule_schedule_capacity_positive_and_more'),
    ]

    operations = [
        migrations.RunPython(
            add_postgresql_overlap_constraints,
            drop_postgresql_overlap_constraints,
        ),
    ]
