from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='BackgroundJob',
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
                ('kind', models.CharField(db_index=True, max_length=64)),
                ('payload', models.JSONField(blank=True, default=dict)),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('pending', '待处理'),
                            ('running', '处理中'),
                            ('succeeded', '成功'),
                            ('failed', '失败可重试'),
                            ('dead', '终止'),
                        ],
                        db_index=True,
                        default='pending',
                        max_length=16,
                    ),
                ),
                ('attempts', models.PositiveIntegerField(default=0)),
                ('max_attempts', models.PositiveIntegerField(default=5)),
                (
                    'run_after',
                    models.DateTimeField(
                        db_index=True,
                        default=django.utils.timezone.now,
                    ),
                ),
                ('locked_at', models.DateTimeField(blank=True, null=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('last_error', models.TextField(blank=True)),
                (
                    'idempotency_key',
                    models.CharField(
                        blank=True,
                        db_index=True,
                        default='',
                        max_length=191,
                    ),
                ),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'background_jobs',
                'ordering': ['run_after', 'id'],
            },
        ),
        migrations.AddIndex(
            model_name='backgroundjob',
            index=models.Index(
                fields=['status', 'run_after'],
                name='bgjob_status_run_after_idx',
            ),
        ),
        migrations.AddConstraint(
            model_name='backgroundjob',
            constraint=models.UniqueConstraint(
                condition=models.Q(('idempotency_key', ''), _negated=True),
                fields=('kind', 'idempotency_key'),
                name='unique_background_job_kind_idempotency',
            ),
        ),
    ]
