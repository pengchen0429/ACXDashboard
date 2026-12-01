from django.db import migrations, models


def retain_parameter_config(apps, schema_editor):
	connection = schema_editor.connection
	if connection.vendor == 'microsoft':
		with connection.cursor() as cursor:
			cursor.execute('''
				INSERT INTO dbo.parameter_config
					(machine, item_no, item_name, plc_address, data_type, scale_factor, unit, control_type)
				SELECT old.machine, old.item_no, old.item_name, old.address,
					old.data_type, old.scale_factor, old.unit, old.control_type
				FROM dbo.cnxdyemachine AS old
				WHERE old.machine IN ('GOD', 'NAN') AND old.data_type = 'ASCII'
					AND old.address IN ('D2000', 'D412')
					AND NOT EXISTS (
						SELECT 1 FROM dbo.parameter_config AS config
						WHERE config.machine = old.machine AND config.item_no = old.item_no
					)
				ORDER BY old.id
			''')
		return
	config = apps.get_model('dyecontrol', 'ParameterConfig')
	legacy = apps.get_model('dyecontrol', 'CnxDyeMachine')
	schema_editor.create_model(config)
	rows = legacy.objects.using(connection.alias).order_by('id').values(
		'machine', 'item_no', 'item_name', 'address', 'data_type', 'scale_factor', 'unit', 'control_type',
	)
	configs = []
	for row in rows:
		row['plc_address'] = row.pop('address')
		configs.append(config(**row))
	config.objects.using(connection.alias).bulk_create(configs)


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0008_import_parameter_config')]
	operations = [
		migrations.CreateModel(
			name='ParameterConfig',
			fields=[
				('id', models.BigAutoField(primary_key=True, serialize=False)),
				('machine', models.CharField(max_length=20)),
				('item_no', models.CharField(max_length=20)),
				('item_name', models.CharField(max_length=100)),
				('plc_address', models.CharField(max_length=50)),
				('data_type', models.CharField(max_length=20)),
				('scale_factor', models.DecimalField(max_digits=10, decimal_places=4)),
				('unit', models.CharField(max_length=20, null=True, blank=True)),
				('control_type', models.CharField(max_length=10, null=True, blank=True)),
			],
			options={'db_table': 'parameter_config', 'managed': False},
		),
		migrations.RunPython(retain_parameter_config),
		migrations.DeleteModel('CnxDyeHistory'),
		migrations.DeleteModel('CnxDyeMachine'),
	]