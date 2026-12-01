from django import forms
from django.contrib import admin

from .models import MachineInfo, ShiftList


@admin.register(MachineInfo)
class MachineInfoAdmin(admin.ModelAdmin):
	list_display = ('line_name', 'site', 'line_type', 'machin_type', 'speed', 'area_name', 'update_time')
	search_fields = ('line_name',)
	list_filter = ('site', 'line_type', 'area_name')
	ordering = ('site', 'line_name', 'id')
	readonly_fields = ('id', 'create_time', 'update_time')


class ShiftListForm(forms.ModelForm):
	shifttime = forms.RegexField(
		r'(?:[01][0-9]|2[0-3]):[0-5][0-9]~(?:[01][0-9]|2[0-3]):[0-5][0-9]\Z',
		label='班次时间', max_length=20, help_text='格式：08:30~20:30；夜班可填 20:30~08:30。',
		error_messages={'invalid': '请输入有效的班次时间，例如 08:30~20:30。'},
	)

	class Meta:
		model = ShiftList
		fields = ('shift', 'shifttime')


@admin.register(ShiftList)
class ShiftListAdmin(admin.ModelAdmin):
	form = ShiftListForm
	list_display = ('id', 'shift', 'shifttime')
	list_display_links = ('shift',)
	ordering = ('id',)
