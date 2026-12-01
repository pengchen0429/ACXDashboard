from django.db import migrations, models
from django.utils import timezone


def add_descriptions(apps, schema_editor):
    if schema_editor.connection.vendor != 'microsoft':
        return
    model = apps.get_model('productionplan', 'ProductionPlanTime')
    for field in model._meta.local_fields:
        schema_editor.execute(
            "EXEC sys.sp_addextendedproperty @name=N'MS_Description', @value=%s, "
            "@level0type=N'SCHEMA', @level0name=N'dbo', @level1type=N'TABLE', @level1name=%s, "
            "@level2type=N'COLUMN', @level2name=%s",
            [str(field.verbose_name), model._meta.db_table, field.column],
        )


class Migration(migrations.Migration):
    dependencies = [('productionplan', '0004_machineinfo_machin_type')]

    operations = [
        migrations.CreateModel(
            name='ProductionPlanTime',
            fields=[
                ('id', models.AutoField('主键', primary_key=True, serialize=False)),
                ('line_name', models.CharField('产线名称', max_length=100)),
                ('opentime', models.DateTimeField('开机时间')),
                ('endtime', models.DateTimeField('停机时间')),
                ('shift', models.CharField('班次', max_length=50)),
                ('create_time', models.DateTimeField('创建时间', default=timezone.now)),
                ('update_time', models.DateTimeField('更新时间', default=timezone.now)),
            ],
            options={
                'db_table': 'productionplantime',
                'verbose_name': '生产计划时间',
                'verbose_name_plural': '生产计划时间',
            },
        ),
        migrations.RunPython(add_descriptions, migrations.RunPython.noop),
    ]