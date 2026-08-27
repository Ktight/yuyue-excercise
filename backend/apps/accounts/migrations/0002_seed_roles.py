from django.db import migrations


ROLE_CODES = ("owner", "coach", "member")


def seed_roles(apps, schema_editor):
    role_model = apps.get_model("accounts", "Role")
    for code in ROLE_CODES:
        role_model.objects.get_or_create(code=code)


def remove_unreferenced_seed_roles(apps, schema_editor):
    role_model = apps.get_model("accounts", "Role")
    account_role_model = apps.get_model("accounts", "AccountRole")

    for role in role_model.objects.filter(code__in=ROLE_CODES):
        if not account_role_model.objects.filter(role_id=role.pk).exists():
            role.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_roles, remove_unreferenced_seed_roles),
    ]
