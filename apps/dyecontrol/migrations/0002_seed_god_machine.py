from decimal import Decimal

from django.db import migrations


PARAMETERS = (
    (118, '52-1', '车速', 'D100', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (65, '52-2', '预红外线温度', 'D495', 'BCD', '0.1000', '?', 'READ_OK'),
    (66, '52-3', '预烘箱温度', 'D483', 'BCD', '0.1000', '?', 'READ_OK'),
    (67, '52-4', '热熔箱温度', 'D486', 'BCD', '0.1000', '?', 'READ_OK'),
    (68, '52-5', '中间烘箱燃烧器标记为关闭', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (69, '52-6', '中间烘箱循环风机标记为关闭', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (70, '52-7', '中间烘箱顶门标记为开启', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (71, '52-8', '中间烘箱排烟风门标记为100%关闭', 'D123', 'BCD', '1.0000', '%', 'READ_OK'),
    (72, '52-9', '红外线温度', 'D496', 'UINT', '0.1000', '?', 'READ_OK'),
    (73, '52-10', '最终烘箱温度', 'D492', 'UINT', '0.1000', '?', 'READ_OK'),
    (74, '52-11', '汽蒸箱温度', 'D464', 'BCD', '0.1000', '?', 'READ_OK'),
    (75, '52-12', '清洗槽1温度', 'D460', 'BCD', '0.1000', '?', 'READ_OK'),
    (76, '52-13', '清洗槽2温度', 'D461', 'BCD', '0.1000', '?', 'READ_OK'),
    (77, '52-14', '清洗槽3温度', 'D462', 'BCD', '0.1000', '?', 'READ_OK'),
    (78, '52-15', '清洗槽4温度', 'D463', 'BCD', '0.1000', '?', 'READ_OK'),
    (79, '52-16', '进带速度微调', 'D1239', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (80, '52-17', '中间速度微调', 'D1244', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (81, '52-18', '出带速度微调', 'D1249', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (82, '52-19', '热熔箱出带拉拔电机', 'D1254', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (83, '52-20', '最终烘箱电机', 'D1309', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (84, '52-21', '最终烘箱出带拉拔电机', 'D1314', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (85, '52-22', '热熔箱出带拉拔张力摆臂', 'D1254', 'BCD', '0.1000', 'm/min', 'READ_OK'),
    (86, '52-23', '扎光', 'D135', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (87, '52-24', '汽蒸箱蒸汽流量', 'NA', 'BCD', '1.0000', '', 'UNSUPPORTED'),
    (88, '52-25', '涂层槽测量温度', 'NA', 'BCD', '1.0000', '?', 'UNSUPPORTED'),
    (89, '52-26', '涂层电导率', 'D3114', 'BCD', '1.0000', '', 'READ_OK'),
    (90, '52-27', '染缸压力', 'D133', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (91, '52-28', '还原清洗槽1压力', 'D136', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (92, '52-29', '还原清洗槽2压力', 'D137', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (93, '52-30', '涂层缸压力', 'D139', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (94, '52-31', '热熔箱出带温度', 'NA', 'BCD', '1.0000', '?', 'UNSUPPORTED'),
    (95, '52-32', '热熔箱风机流量', 'DB4.DBD116', 'FLOAT', '1.0000', 'Nm/S', 'UNSUPPORTED'),
    (96, '52-33', '汽蒸箱出水颜色是浅红色', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (97, '52-34', '热熔箱出口喷淋标记为开', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (98, '52-35', '水洗槽喷淋标记为开', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (99, '52-36', '水洗槽液位标记为开', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (100, '52-37', '第一二吸湿泵压力', 'D498', 'BCD', '1.0000', 'mbar', 'READ_OK'),
    (101, '52-38', '冷风机吹风（染槽&涂层槽）', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (102, '52-39', '水洗槽胶轮压力4Bar', 'D138', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (103, '52-39-1', '最终落带胶轮压力3Bar', 'D141', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (104, '52-40', '主动抽风风机频率', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (105, '52-41', 'J型箱进带胶轮压力2Bar', 'NA', 'BOOL', '1.0000', '', 'UNSUPPORTED'),
    (106, '52-41-1', '储带笼出带A4胶轮压力3Bar', 'D132', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (107, '52-42', '预红外出带胶轮压力3Bar', 'D145', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (108, '52-43', '预烘箱胶轮压力', 'D146', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (109, '52-44', '热熔箱胶轮压力', 'D147', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (110, '52-45', '水洗槽1胶轮压力', 'D148', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (111, '52-46', '水洗槽2胶轮压力', 'D149', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (112, '52-47', '水洗槽3胶轮压力', 'D150', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (113, '52-48', '水洗槽4胶轮压力', 'D151', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (114, '52-49', '中间烘箱胶轮压力', 'D152', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (115, '52-50', '涂层槽胶轮压力', 'D139', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (116, '52-51', '最终烘箱进带胶轮压力', 'D154', 'BCD', '0.0100', 'bar', 'READ_OK'),
    (117, '52-52', '最终烘箱出带胶轮压力', 'D155', 'BCD', '0.0100', 'bar', 'READ_OK'),
)


def seed_god_parameters(apps, schema_editor):
    machine_model = apps.get_model('dyecontrol', 'CnxDyeMachine')
    records = machine_model.objects.using(schema_editor.connection.alias)
    for parameter_id, item_no, item_name, address, data_type, scale_factor, unit, status in PARAMETERS:
        records.create(
            machine='GOD',
            host='10.125.176.35',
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
    dependencies = [('dyecontrol', '0001_initial')]

    operations = [migrations.RunPython(seed_god_parameters)]