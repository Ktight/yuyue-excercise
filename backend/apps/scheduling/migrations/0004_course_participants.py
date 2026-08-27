from django.db import migrations, models
import django.db.models.deletion


def copy_primary_members(apps, schema_editor):
    Course = apps.get_model("scheduling", "Course")
    CourseParticipant = apps.get_model("scheduling", "CourseParticipant")
    CourseParticipant.objects.bulk_create(
        CourseParticipant(course_id=course_id, member_id=member_id)
        for course_id, member_id in Course.objects.values_list("id", "member_id")
    )


class Migration(migrations.Migration):
    dependencies = [
        ("people", "0001_initial"),
        ("scheduling", "0003_course_content"),
    ]

    operations = [
        migrations.CreateModel(
            name="CourseParticipant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("course", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="participant_links", to="scheduling.course")),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_participations", to="people.member")),
            ],
            options={
                "indexes": [models.Index(fields=["member", "course"], name="sched_part_member_course_idx")],
                "constraints": [models.UniqueConstraint(fields=("course", "member"), name="scheduling_course_participant_uniq")],
            },
        ),
        migrations.AddField(
            model_name="course",
            name="participants",
            field=models.ManyToManyField(related_name="participating_courses", through="scheduling.CourseParticipant", to="people.member"),
        ),
        migrations.RunPython(copy_primary_members, migrations.RunPython.noop),
    ]
