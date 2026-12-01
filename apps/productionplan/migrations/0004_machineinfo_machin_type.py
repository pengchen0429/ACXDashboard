from django.db import migrations, models


def add_sql_server_metadata(apps, schema_editor):
    if schema_editor.connection.vendor != 'microsoft':
        return
    schema_editor.execute(
        "ALTER TABLE [dbo].[lineinfo] ADD CONSTRAINT [DF_lineinfo_machin_type] DEFAULT N'ND' FOR [machin_type]"
    )
    field = apps.get_model('productionplan', 'MachineInfo')._meta.get_field('machin_type')
    schema_editor.execute(
        "EXEC sys.sp_addextendedproperty @name=N'MS_Description', @value=%s, "
        "@level0type=N'SCHEMA', @level0name=N'dbo', @level1type=N'TABLE', @level1name=N'lineinfo', "
        "@level2type=N'COLUMN', @level2name=N'machin_type'",
        [str(field.verbose_name)],
    )


def drop_sql_server_default(apps, schema_editor):
    if schema_editor.connection.vendor == 'microsoft':
        schema_editor.execute('ALTER TABLE [dbo].[lineinfo] DROP CONSTRAINT [DF_lineinfo_machin_type]')


class Migration(migrations.Migration):
    dependencies = [('productionplan', '0003_machineinfo_admin_label')]

    operations = [
        migrations.AddField(
            model_name='machineinfo',
            name='machin_type',
            field=models.CharField('机台类型', max_length=50, default='ND'),
        ),
        migrations.RunPython(add_sql_server_metadata, drop_sql_server_default),
    ]