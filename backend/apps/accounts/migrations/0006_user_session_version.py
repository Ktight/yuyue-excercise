from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0005_user_account_status_user_consent_version_and_more')]

    operations = [
        migrations.AddField(
            model_name='user',
            name='session_version',
            field=models.PositiveIntegerField(default=0),
        ),
    ]
