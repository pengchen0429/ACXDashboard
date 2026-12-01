from django.db import models
from django.utils import timezone


class MachineInfo(models.Model):
	id = models.AutoField('主键', primary_key=True)
	site = models.CharField('工厂', max_length=50)
	line_name = models.CharField('产线名称', max_length=100)
	line_type = models.CharField('产线类型', max_length=50)
	machin_type = models.CharField('机台类型', max_length=50, default='ND')
	speed = models.DecimalField('车速', max_digits=10, decimal_places=2, null=True, blank=True)
	area_name = models.CharField('区域', max_length=50, null=True, blank=True)
	create_time = models.DateTimeField('创建时间', null=True, blank=True, default=timezone.now)
	update_time = models.DateTimeField('更新时间', null=True, blank=True, default=timezone.now)

	class Meta:
		db_table = 'lineinfo'
		verbose_name = '产线信息'
		verbose_name_plural = '产线信息'


class ProductionPlanTime(models.Model):
	id = models.AutoField('主键', primary_key=True)
	site = models.CharField('工厂', max_length=50, null=True, db_index=True)
	line_name = models.CharField('产线名称', max_length=100)
	opentime = models.DateTimeField('开机时间')
	endtime = models.DateTimeField('停机时间')
	shift = models.CharField('班次', max_length=50)
	create_time = models.DateTimeField('创建时间', default=timezone.now)
	update_time = models.DateTimeField('更新时间', default=timezone.now)

	class Meta:
		db_table = 'productionplantime'
		verbose_name = '生产计划时间'
		verbose_name_plural = '生产计划时间'


class ShiftList(models.Model):
	id = models.AutoField('主键', primary_key=True)
	shift = models.CharField('班次', max_length=50)
	shifttime = models.CharField('班次时间', max_length=20)

	class Meta:
		db_table = 'shiftlist'
		verbose_name = '班次'
		verbose_name_plural = '班次'
