import django.db.models.deletion
from django.db import migrations, models


def assign_existing_records_to_primary_member(apps, schema_editor):
    TrainingRecord = apps.get_model("training", "TrainingRecord")
    for record in TrainingRecord.objects.select_related("course").iterator():
        record.member_id = record.course.member_id
        record.save(update_fields=["member_id"])


class Migration(migrations.Migration):
    dependencies = [
        ("people", "0002_member_registration_application"),
        ("scheduling", "0004_course_participants"),
        ("training", "0003_media_storage_operations"),
    ]

    operations = [
        migrations.AddField(
            model_name="trainingrecord",
            name="member",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="training_records",
                to="people.member",
            ),
        ),
        migrations.RunPython(
            assign_existing_records_to_primary_member,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="trainingrecord",
            name="member",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="training_records",
                to="people.member",
            ),
        ),
        migrations.AlterField(
            model_name="trainingrecord",
            name="course",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="training_records",
                to="scheduling.course",
            ),
        ),
        migrations.AddConstraint(
            model_name="trainingrecord",
            constraint=models.UniqueConstraint(
                fields=("course", "member"),
                name="training_record_course_member_uniq",
            ),
        ),
    ]
