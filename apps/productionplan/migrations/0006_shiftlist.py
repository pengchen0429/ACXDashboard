from django.db import migrations, models


def initialize_shifts(apps, schema_editor):
    model = apps.get_model('productionplan', 'ShiftList')
    shifts = model.objects.using(schema_editor.connection.alias)
    shifts.create(id=1, shift='白班', shifttime='08:30~20:30')
    shifts.create(id=2, shift='夜班', shifttime='20:30~08:30')

    if schema_editor.connection.vendor != 'microsoft':
        return
    for field in model._meta.local_fields:
        schema_editor.execute(
            "EXEC sys.sp_addextendedproperty @name=N'MS_Description', @value=%s, "
            "@level0type=N'SCHEMA', @level0name=N'dbo', @level1type=N'TABLE', @level1name=N'shiftlist', "
            "@level2type=N'COLUMN', @level2name=%s",
            [str(field.verbose_name), field.column],
        )


class Migration(migrations.Migration):
    dependencies = [('productionplan', '0005_productionplantime')]

    operations = [
        migrations.CreateModel(
            name='ShiftList',
            fields=[
                ('id', models.AutoField('主键', primary_key=True, serialize=False)),
                ('shift', models.CharField('班次', max_length=50)),
                ('shifttime', models.CharField('班次时间', max_length=20)),
            ],
            options={'db_table': 'shiftlist', 'verbose_name': '班次', 'verbose_name_plural': '班次'},
        ),
        migrations.RunPython(initialize_shifts, migrations.RunPython.noop),
    ]