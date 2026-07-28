from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('attendance', '0001_initial'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='attendance',
            index=models.Index(
                fields=['schedule', 'status'],
                name='attendance_sched_status_idx',
            ),
        ),
    ]
