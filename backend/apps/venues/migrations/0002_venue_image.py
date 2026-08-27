from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("venues", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="venue",
            name="image",
            field=models.CharField(blank=True, default="", max_length=1024),
        ),
    ]
