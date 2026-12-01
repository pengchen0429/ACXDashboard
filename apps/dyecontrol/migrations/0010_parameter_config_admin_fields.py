from django.db import migrations, models


def add_local_tolerance_fields(apps, schema_editor):
	if schema_editor.connection.vendor != 'microsoft':
		config = apps.get_model('dyecontrol', 'ParameterConfig')
		for name in ('tolerance_min', 'tolerance_max'):
			schema_editor.add_field(config, config._meta.get_field(name))


def remove_local_tolerance_fields(apps, schema_editor):
	if schema_editor.connection.vendor != 'microsoft':
		config = apps.get_model('dyecontrol', 'ParameterConfig')
		for name in ('tolerance_max', 'tolerance_min'):
			schema_editor.remove_field(config, config._meta.get_field(name))


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0009_remove_legacy_dye_tables')]
	operations = [
		migrations.AddField('parameterconfig', 'tolerance_min', models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)),
		migrations.AddField('parameterconfig', 'tolerance_max', models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)),
		migrations.AlterUniqueTogether('parameterconfig', {('machine', 'item_no')}),
		migrations.AlterModelOptions('parameterconfig', {'managed': False, 'verbose_name': '\u53c2\u6570\u914d\u7f6e', 'verbose_name_plural': '\u53c2\u6570\u914d\u7f6e'}),
		migrations.RunPython(add_local_tolerance_fields, remove_local_tolerance_fields),
	]