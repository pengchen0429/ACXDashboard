from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('productionplan', '0002_lineinfo')]

    operations = [
        migrations.AlterModelOptions(
            name='machineinfo',
            options={'verbose_name': '产线信息', 'verbose_name_plural': '产线信息'},
        ),
    ]