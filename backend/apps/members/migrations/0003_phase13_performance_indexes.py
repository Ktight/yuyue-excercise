from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('members', '0002_studentprofile_member_card_active'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='studentprofile',
            index=models.Index(
                fields=['company', 'member_card_expire'],
                name='student_company_expire_idx',
            ),
        ),
    ]
