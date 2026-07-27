import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('companies', '0002_store_room'),
        ('training', '0003_unique_active_training_plan'),
    ]

    operations = [
        migrations.CreateModel(
            name='UploadedMediaAsset',
            fields=[
                (
                    'id',
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name='ID',
                    ),
                ),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                (
                    'media_type',
                    models.CharField(
                        choices=[('image', '图片'), ('video', '视频')],
                        max_length=10,
                    ),
                ),
                ('storage_name', models.CharField(max_length=500, unique=True)),
                ('file_url', models.URLField(max_length=1000, unique=True)),
                ('thumbnail_url', models.URLField(blank=True, max_length=1000)),
                (
                    'company',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to='companies.company',
                    ),
                ),
                (
                    'uploader',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='uploaded_training_assets',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                'db_table': 'uploaded_media_assets',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddField(
            model_name='classmedia',
            name='upload_asset',
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='attachment',
                to='training.uploadedmediaasset',
            ),
        ),
    ]
