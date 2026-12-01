from decimal import Decimal

from django.db import migrations, models


PARAMETERS = (
    (1, '52-1', '车速', 'D100', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (12, '52-2', '预红外线温度', 'D495', 'BCD', '0.1000', '?', 'READ_OK'),
    (13, '52-3', '预烘箱温度', 'D483', 'BCD', '0.1000', '?', 'READ_OK'),
    (14, '52-4', '热熔箱温度', 'D486', 'BCD', '0.1000', '?', 'READ_OK'),
    (15, '52-5', '中间烘箱燃烧器关闭', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (16, '52-6', '中间烘箱循环风机关闭', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (17, '52-7', '中间烘箱顶门标记为开启', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (18, '52-8', '中间烘箱排烟风门关闭', 'D123', 'BCD', '1.0000', '%', 'READ_OK'),
    (19, '52-9', '红外线温度', 'D496', 'BCD', '0.1000', '?', 'READ_OK'),
    (20, '52-10', '最终烘箱温度', 'D492', 'BCD', '0.1000', '?', 'READ_OK'),
    (21, '52-11', '汽蒸箱温度', 'D464', 'BCD', '0.1000', '?', 'READ_OK'),
    (22, '52-12', '清洗槽1温度', 'D460', 'BCD', '0.1000', '?', 'READ_OK'),
    (23, '52-13', '清洗槽2温度', 'D461', 'BCD', '0.1000', '?', 'READ_OK'),
    (24, '52-14', '清洗槽3温度', 'D462', 'BCD', '0.1000', '?', 'READ_OK'),
    (25, '52-15', '清洗槽4温度', 'D463', 'BCD', '0.1000', '?', 'READ_OK'),
    (26, '52-16', '进带速度', 'D1239', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (27, '52-17', '中间速度', 'D1244', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (28, '52-18', '出带速度', 'D1249', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (29, '52-19', '热熔箱出带拉拔电机', 'D1254', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (30, '52-20', '最终烘箱电机', 'D1309', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (31, '52-21', '最终烘箱出带拉拔电机', 'D1314', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (32, '52-22', '热熔箱出带拉拔张力摆臂', 'D1254', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (33, '52-23', '扎光', 'D135', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (34, '52-24', '汽蒸箱蒸汽流量', 'NA', 'BCD', '1.0000', '', 'UNSUPPORTED'),
    (35, '52-25', '涂层槽测量温度', 'NA', 'BCD', '1.0000', '?', 'UNSUPPORTED'),
    (36, '52-26', '涂层电导率', 'D3114', 'BCD', '1.0000', '', 'READ_OK'),
    (37, '52-27', '染缸压力', 'D133', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (38, '52-28', '还原清洗槽1压力', 'D136', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (39, '52-29', '还原清洗槽2压力', 'D137', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (40, '52-30', '涂层缸压力', 'D139', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (41, '52-31', '热熔箱出带温度', 'NA', 'BCD', '1.0000', '?', 'UNSUPPORTED'),
    (42, '52-32', '热熔箱风机流量', 'DB4.DBD116', 'FLOAT', '1.0000', 'Nm/S', 'UNSUPPORTED'),
    (43, '52-33', '汽蒸箱出水颜色', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (44, '52-34', '热熔箱出口喷淋开', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (45, '52-35', '水洗槽喷淋开', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (46, '52-36', '水洗槽液位开', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (47, '52-37', '第一二吸湿泵压力', 'D498', 'BCD', '1.0000', 'mbar', 'READ_OK'),
    (48, '52-38', '冷风机吹风（染槽&涂层槽）', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (49, '52-39', '水洗槽胶轮压力4Bar', 'D138', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (50, '52-39-1', '最终落带胶轮压力3Bar', 'D141', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (51, '52-40', '主动抽风风机频率', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (52, '52-41', 'J型箱进带胶轮压力2Bar', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (53, '52-41-1', '储带笼出带A4胶轮压力3Bar', 'D132', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (54, '52-42', '预红外出带胶轮压力3Bar', 'D145', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (55, '52-43', '预烘箱胶轮压力', 'D146', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (56, '52-44', '热熔箱胶轮压力', 'D147', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (57, '52-45', '水洗槽1胶轮压力', 'D148', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (58, '52-46', '水洗槽2胶轮压力', 'D149', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (59, '52-47', '水洗槽3胶轮压力', 'D150', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (60, '52-48', '水洗槽4胶轮压力', 'D151', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (61, '52-49', '中间烘箱胶轮压力', 'D152', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (62, '52-50', '涂层槽胶轮压力', 'D139', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (63, '52-51', '最终烘箱进带胶轮压力', 'D154', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (64, '52-52', '最终烘箱出带胶轮压力', 'D155', 'BCD', '0.0100', 'bar', 'READ_OK'),
)


def seed_parameters(apps, schema_editor):
    machine_model = apps.get_model('dyecontrol', 'CnxDyeMachine')
    records = machine_model.objects.using(schema_editor.connection.alias)
    for parameter_id, item_no, item_name, address, data_type, scale_factor, unit, status in PARAMETERS:
        records.create(
            machine='NAN',
            host='10.125.176.36',
            parameter_id=parameter_id,
            item_no=item_no,
            item_name=item_name,
            address=address,
            data_type=data_type,
            scale_factor=Decimal(scale_factor),
            unit=unit,
            status=status,
        )


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='CnxDyeMachine',
            fields=[
                ('id', models.BigAutoField(primary_key=True, serialize=False)),
                ('machine', models.CharField(max_length=32)),
                ('host', models.GenericIPAddressField()),
                ('parameter_id', models.PositiveIntegerField()),
                ('item_no', models.CharField(max_length=32)),
                ('item_name', models.CharField(max_length=128)),
                ('address', models.CharField(max_length=32)),
                ('data_type', models.CharField(max_length=16)),
                ('scale_factor', models.DecimalField(decimal_places=4, max_digits=12)),
                ('unit', models.CharField(blank=True, max_length=16)),
                ('status', models.CharField(max_length=16)),
            ],
            options={'db_table': 'cnxdyemachine'},
        ),
        migrations.RunPython(seed_parameters, migrations.RunPython.noop),
    ]