from django.contrib import admin

from .models import ParameterConfig


@admin.register(ParameterConfig)
class ParameterConfigAdmin(admin.ModelAdmin):
	list_display = (
		'machine', 'item_no', 'item_name', 'plc_address', 'data_type', 'scale_factor',
		'tolerance_min', 'tolerance_max', 'unit', 'control_type',
	)
	list_filter = ('machine', 'data_type', 'control_type')
	search_fields = ('machine', 'item_no', 'item_name', 'plc_address')
	ordering = ('machine', 'id')