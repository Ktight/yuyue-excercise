from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('training', '0004_uploaded_media_asset'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='trainingplan',
            index=models.Index(
                fields=['company', 'status'],
                name='plan_company_status_idx',
            ),
        ),
        migrations.AddIndex(
            model_name='classrecord',
            index=models.Index(
                fields=['company', 'class_date'],
                name='record_company_date_idx',
            ),
        ),
        migrations.AddIndex(
            model_name='classrecord',
            index=models.Index(
                fields=['company', 'status'],
                name='record_company_status_idx',
            ),
        ),
    ]
