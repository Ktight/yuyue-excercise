from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0003_courseschedule_coursebooking_and_more'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='coursetemplate',
            index=models.Index(
                fields=['company', 'status'],
                name='template_company_status_idx',
            ),
        ),
        migrations.AddIndex(
            model_name='courseschedule',
            index=models.Index(
                fields=['company', 'status', 'course_date'],
                name='schedule_comp_status_date_idx',
            ),
        ),
        migrations.AddIndex(
            model_name='coursebooking',
            index=models.Index(
                fields=['schedule', 'status'],
                name='booking_schedule_status_idx',
            ),
        ),
    ]
