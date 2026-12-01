from collections import Counter

from django.db import migrations


def import_parameter_config(apps, schema_editor):
	connection = schema_editor.connection
	if connection.vendor != 'microsoft':
		return
	machine_model = apps.get_model('dyecontrol', 'CnxDyeMachine')
	rows = list(
		machine_model.objects.using(connection.alias)
		.filter(machine__in=('GOD', 'NAN'), status__in=('READ_OK', 'UNSUPPORTED'))
		.order_by('id')
		.values_list('machine', 'item_no', 'item_name', 'address', 'data_type', 'scale_factor', 'unit')
	)
	if Counter(row[0] for row in rows) != {'GOD': 54, 'NAN': 54}:
		raise RuntimeError('Expected 54 source parameters per machine for the initial import.')
	with connection.cursor() as cursor:
		cursor.execute('SELECT COUNT_BIG(*) FROM dbo.parameter_config WITH (TABLOCKX, HOLDLOCK)')
		if cursor.fetchone()[0]:
			raise RuntimeError('Expected parameter_config to be empty for the initial import.')
		cursor.execute('DROP INDEX UK_parameter_machine_plcaddr ON dbo.parameter_config')
		cursor.execute('CREATE INDEX IX_parameter_machine_plcaddr ON dbo.parameter_config(machine, plc_address)')
		cursor.executemany(
			'INSERT INTO dbo.parameter_config '
			'(machine, item_no, item_name, plc_address, data_type, scale_factor, unit) '
			'VALUES (%s, %s, %s, %s, %s, %s, %s)',
			rows,
		)


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0007_create_process_tables')]
	operations = [migrations.RunPython(import_parameter_config)]