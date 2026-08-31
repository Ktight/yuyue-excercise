from django.db import migrations, models


def populate_positive_costs(apps, schema_editor):
    CourseTemplate = apps.get_model("scheduling", "CourseTemplate")
    CourseTemplate.objects.filter(count_cost=0).update(count_cost=1)
    CourseTemplate.objects.filter(stored_value_cost=0).update(stored_value_cost=1)


class Migration(migrations.Migration):
    dependencies = [("scheduling", "0006_v2_consistency_constraints")]

    operations = [
        migrations.RunPython(populate_positive_costs, migrations.RunPython.noop),
        migrations.AlterField(model_name="coursetemplate", name="count_cost", field=models.PositiveIntegerField(default=1)),
        migrations.AlterField(model_name="coursetemplate", name="stored_value_cost", field=models.PositiveBigIntegerField(default=1)),
        migrations.AddConstraint(model_name="coursetemplate", constraint=models.CheckConstraint(condition=models.Q(count_cost__gt=0), name="scheduling_template_count_cost_positive")),
        migrations.AddConstraint(model_name="coursetemplate", constraint=models.CheckConstraint(condition=models.Q(stored_value_cost__gt=0), name="scheduling_template_stored_cost_positive")),
    ]
