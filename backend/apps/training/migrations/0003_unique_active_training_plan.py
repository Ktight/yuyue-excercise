from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):

    dependencies = [
        ('training', '0002_training_plan_phase_9'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='trainingplan',
            constraint=models.UniqueConstraint(
                fields=('student',),
                condition=Q(status='active'),
                name='unique_active_training_plan_per_student',
            ),
        ),
    ]
