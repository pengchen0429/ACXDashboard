from decimal import Decimal

from django.db import migrations


def seed_ascii_points(apps, schema_editor):
	machine_model = apps.get_model('dyecontrol', 'CnxDyeMachine')
	records = machine_model.objects.using(schema_editor.connection.alias)
	for machine, host, first_parameter_id in (
		('NAN', '10.125.176.36', 119),
		('GOD', '10.125.176.35', 121),
	):
		for offset, (address, name) in enumerate((('D2000', '批次信息'), ('D412', '产品名称'))):
			if records.filter(machine=machine, host=host, address=address, data_type='ASCII').exists():
				continue
			parameter_id = first_parameter_id + offset
			while records.filter(parameter_id=parameter_id).exists():
				parameter_id += 1
			records.create(
				machine=machine, host=host, parameter_id=parameter_id, item_no=address,
				item_name=name, address=address, data_type='ASCII',
				scale_factor=Decimal('1.0000'), unit='', status='CONFIGURED',
			)


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0002_seed_god_machine')]
	operations = [migrations.RunPython(seed_ascii_points)]