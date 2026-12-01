from django.db import migrations, models
from django.utils import timezone


def add_descriptions(apps, schema_editor):
    if schema_editor.connection.vendor != 'microsoft':
        return
    table = apps.get_model('productionplan', 'MachineInfo')._meta
    for field in table.local_fields:
        schema_editor.execute(
            "EXEC sys.sp_addextendedproperty @name=N'MS_Description', @value=%s, "
            "@level0type=N'SCHEMA', @level0name=N'dbo', @level1type=N'TABLE', @level1name=%s, "
            "@level2type=N'COLUMN', @level2name=%s",
            [str(field.verbose_name), table.db_table, field.column],
        )


def drop_descriptions(apps, schema_editor):
    if schema_editor.connection.vendor != 'microsoft':
        return
    table = apps.get_model('productionplan', 'MachineInfo')._meta
    for field in table.local_fields:
        schema_editor.execute(
            "EXEC sys.sp_dropextendedproperty @name=N'MS_Description', "
            "@level0type=N'SCHEMA', @level0name=N'dbo', @level1type=N'TABLE', @level1name=%s, "
            "@level2type=N'COLUMN', @level2name=%s",
            [table.db_table, field.column],
        )


class Migration(migrations.Migration):
    dependencies = [('productionplan', '0001_initial')]

    operations = [
        migrations.RenameField('machineinfo', 'machine_name', 'line_name'),
        migrations.RenameField('machineinfo', 'machine_type', 'line_type'),
        migrations.AlterModelTable('machineinfo', 'lineinfo'),
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.AlterField('machineinfo', 'id', models.AutoField('主键', primary_key=True, serialize=False)),
            migrations.AlterField('machineinfo', 'site', models.CharField('工厂', max_length=50)),
            migrations.AlterField('machineinfo', 'line_name', models.CharField('产线名称', max_length=100)),
            migrations.AlterField('machineinfo', 'line_type', models.CharField('产线类型', max_length=50)),
            migrations.AlterField('machineinfo', 'speed', models.DecimalField('车速', max_digits=10, decimal_places=2, null=True, blank=True)),
            migrations.AlterField('machineinfo', 'area_name', models.CharField('区域', max_length=50, null=True, blank=True)),
            migrations.AlterField('machineinfo', 'create_time', models.DateTimeField('创建时间', null=True, blank=True, default=timezone.now)),
            migrations.AlterField('machineinfo', 'update_time', models.DateTimeField('更新时间', null=True, blank=True, default=timezone.now)),
        ]),
        migrations.RunPython(add_descriptions, drop_descriptions),
    ]