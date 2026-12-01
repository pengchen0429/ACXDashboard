from django.db import models


class ParameterConfig(models.Model):
	id = models.BigAutoField(primary_key=True)
	machine = models.CharField(max_length=20)
	item_no = models.CharField(max_length=20)
	item_name = models.CharField(max_length=100)
	plc_address = models.CharField(max_length=50)
	data_type = models.CharField(max_length=20)
	scale_factor = models.DecimalField(max_digits=10, decimal_places=4)
	tolerance_min = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
	tolerance_max = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
	unit = models.CharField(max_length=20, null=True, blank=True)
	control_type = models.CharField(max_length=10, null=True, blank=True)

	class Meta:
		db_table = 'parameter_config'
		managed = False
		unique_together = (('machine', 'item_no'),)
		verbose_name = '参数配置'
		verbose_name_plural = verbose_name
