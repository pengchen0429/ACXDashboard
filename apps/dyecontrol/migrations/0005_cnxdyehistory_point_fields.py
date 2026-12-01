from django.db import migrations, models


def require_empty_history(apps, schema_editor):
	history = apps.get_model('dyecontrol', 'CnxDyeHistory')
	if history.objects.using(schema_editor.connection.alias).exists():
		raise RuntimeError('Cannot replace the snapshot column while cnxdyehistory contains records.')


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0004_cnxdyehistory')]
	operations = [
		migrations.RunPython(require_empty_history),
		migrations.AddField('cnxdyehistory', 'machine', models.CharField(max_length=32)),
		migrations.AddField('cnxdyehistory', 'batch_no', models.CharField(max_length=32, null=True, blank=True)),
		migrations.AddField('cnxdyehistory', 'product_name', models.CharField(max_length=128, null=True, blank=True)),
		migrations.AddField('cnxdyehistory', 'point_address', models.CharField(max_length=32)),
		migrations.AddField('cnxdyehistory', 'point_value', models.CharField(max_length=128, null=True, blank=True)),
		migrations.AddField('cnxdyehistory', 'control_type', models.CharField(max_length=32, null=True, blank=True)),
		migrations.RemoveField('cnxdyehistory', 'points'),
	]