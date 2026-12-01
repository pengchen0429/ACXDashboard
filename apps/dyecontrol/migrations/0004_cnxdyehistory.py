import django.core.serializers.json
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0003_seed_ascii_points')]
	operations = [
		migrations.CreateModel(
			name='CnxDyeHistory',
			fields=[
				('id', models.BigAutoField(primary_key=True, serialize=False)),
				('collected_at', models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
				('points', models.JSONField(encoder=django.core.serializers.json.DjangoJSONEncoder)),
			],
			options={'db_table': 'cnxdyehistory'},
		),
	]