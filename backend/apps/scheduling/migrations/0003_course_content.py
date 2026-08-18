from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("scheduling", "0002_course_media")]

    operations = [
        migrations.AddField(
            model_name="course",
            name="title",
            field=models.CharField(default="私教课程", max_length=120),
        ),
        migrations.AddField(
            model_name="course",
            name="description",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="course",
            name="practice_reminder",
            field=models.TextField(blank=True, default=""),
        ),
    ]
