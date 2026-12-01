from django.db import migrations, models


def populate_site(apps, schema_editor):
    database = schema_editor.connection.alias
    machines = apps.get_model('productionplan', 'MachineInfo').objects.using(database)
    plans = apps.get_model('productionplan', 'ProductionPlanTime').objects.using(database)
    owners_by_line = {}
    for site, line in machines.values_list('site', 'line_name').distinct():
        owners_by_line.setdefault(line.strip().casefold(), set()).add(site)

    for line in list(plans.order_by().values_list('line_name', flat=True).distinct()):
        owners = owners_by_line.get(line.strip().casefold(), set())
        if len(owners) == 1:
            site = next(iter(owners))
            if site.strip():
                plans.filter(line_name=line, site__isnull=True).update(site=site)

    if schema_editor.connection.vendor == 'microsoft':
        schema_editor.execute(
            "EXEC sys.sp_addextendedproperty @name=N'MS_Description', @value=%s, "
            "@level0type=N'SCHEMA', @level0name=N'dbo', @level1type=N'TABLE', @level1name=N'productionplantime', "
            "@level2type=N'COLUMN', @level2name=N'site'",
            [str(plans.model._meta.get_field('site').verbose_name)],
        )


class Migration(migrations.Migration):
    dependencies = [('productionplan', '0006_shiftlist')]

    operations = [
        migrations.AddField(
            model_name='productionplantime',
            name='site',
            field=models.CharField('工厂', max_length=50, null=True, db_index=True),
        ),
        migrations.RunPython(populate_site, migrations.RunPython.noop),
    ]