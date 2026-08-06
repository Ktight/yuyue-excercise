from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('members', '0005_bodyassessment_assessment_height_positive_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='MembershipTransaction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('kind', models.CharField(choices=[('booking_debit', '预约扣次'), ('booking_refund', '取消返还'), ('manual_adjustment', '人工调整')], max_length=32)),
                ('delta', models.IntegerField()),
                ('balance_before', models.PositiveIntegerField()),
                ('balance_after', models.PositiveIntegerField()),
                ('idempotency_key', models.CharField(max_length=128, unique=True)),
                ('source_type', models.CharField(blank=True, max_length=32)),
                ('source_id', models.CharField(blank=True, max_length=64)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('actor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='membership_transactions_created', to=settings.AUTH_USER_MODEL)),
                ('company', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='companies.company')),
                ('profile', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='membership_transactions', to='members.studentprofile')),
            ],
            options={
                'db_table': 'membership_transactions',
                'ordering': ['created_at', 'id'],
            },
        ),
        migrations.AddConstraint(
            model_name='membershiptransaction',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ('balance_after', models.F('balance_before') + models.F('delta'))
                ),
                name='membership_transaction_balances_match_delta',
            ),
        ),
    ]
