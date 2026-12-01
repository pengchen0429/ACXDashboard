from django.db import migrations, models


def move_status_after_control_type(apps, schema_editor):
	if schema_editor.connection.vendor != 'microsoft':
		return
	schema_editor.execute('ALTER TABLE [cnxdyemachine] ADD [status_reordered] nvarchar(16) NULL')
	schema_editor.execute('UPDATE [cnxdyemachine] SET [status_reordered] = [status]')
	schema_editor.execute('ALTER TABLE [cnxdyemachine] ALTER COLUMN [status_reordered] nvarchar(16) NOT NULL')
	schema_editor.execute('ALTER TABLE [cnxdyemachine] DROP COLUMN [status]')
	schema_editor.execute("EXEC sp_rename N'cnxdyemachine.status_reordered', N'status', N'COLUMN'")


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0005_cnxdyehistory_point_fields')]
	operations = [
		migrations.AddField(
			model_name='cnxdyemachine', name='control_type',
			field=models.CharField('控制类型', max_length=32, null=True, blank=True),
		),
		migrations.RunPython(move_status_after_control_type, migrations.RunPython.noop),
	]