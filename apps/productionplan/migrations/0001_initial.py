from django.db import migrations, models
from django.utils import timezone


def create_machineinfo(apps, schema_editor):
    if schema_editor.connection.vendor != 'microsoft':
        schema_editor.create_model(apps.get_model('productionplan', 'MachineInfo'))
        return

    schema_editor.execute('''
        CREATE TABLE [dbo].[machineinfo] (
            [id] INT IDENTITY(1,1) PRIMARY KEY,
            [site] NVARCHAR(50) NOT NULL,
            [machine_name] NVARCHAR(100) NOT NULL,
            [machine_type] NVARCHAR(50) NOT NULL,
            [speed] DECIMAL(10,2) NULL,
            [area_name] NVARCHAR(50) NULL,
            [create_time] DATETIME NULL DEFAULT GETDATE(),
            [update_time] DATETIME NULL DEFAULT GETDATE()
        )
    ''')


def drop_machineinfo(apps, schema_editor):
    if schema_editor.connection.vendor == 'microsoft':
        schema_editor.execute('DROP TABLE [dbo].[machineinfo]')
    else:
        schema_editor.delete_model(apps.get_model('productionplan', 'MachineInfo'))


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.CreateModel(
                name='MachineInfo',
                fields=[
                    ('id', models.AutoField(primary_key=True, serialize=False)),
                    ('site', models.CharField(max_length=50)),
                    ('machine_name', models.CharField(max_length=100)),
                    ('machine_type', models.CharField(max_length=50)),
                    ('speed', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
                    ('area_name', models.CharField(blank=True, max_length=50, null=True)),
                    ('create_time', models.DateTimeField(blank=True, default=timezone.now, null=True)),
                    ('update_time', models.DateTimeField(blank=True, default=timezone.now, null=True)),
                ],
                options={'db_table': 'machineinfo'},
            ),
        ]),
        migrations.RunPython(create_machineinfo, drop_machineinfo),
    ]