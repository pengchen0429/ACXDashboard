from datetime import datetime, timedelta

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts.decorators import page_permission_required
from .process import RequirementForm, read_process_data, save_requirement

from .services import (read_comparison_options, read_inspection_details, read_inspection_history,
	read_inspection_options, read_overview_points, read_parameter_comparison)


@page_permission_required('view_dyecontrol')
def dyecontrol(request):
	return render(request, 'dyecontrol/vue_page.html')


@never_cache
@login_required(login_url='login')
@page_permission_required('view_dyecontrol')
@require_GET
def dyecontrol_overview(request):
	return JsonResponse(read_overview_points())


@never_cache
@login_required(login_url='login')
@page_permission_required('view_dyecontrol')
@require_http_methods(['GET', 'POST'])
def process_requirements(request):
	can_edit = request.user.has_perm('dyecontrol.change_parameterconfig')
	if request.method == 'GET':
		return JsonResponse({**read_process_data(request.GET.get('product')), 'can_edit': can_edit})
	if not can_edit:
		return JsonResponse({'error': '没有工艺参数编辑权限。'}, status=403)
	form = RequirementForm(request.POST)
	if not form.is_valid():
		return JsonResponse({'error': '；'.join(str(message) for messages in form.errors.values() for message in messages)}, status=400)
	try:
		save_requirement(form.cleaned_data)
	except ValueError as error:
		return JsonResponse({'error': str(error)}, status=409)
	return JsonResponse({'saved': True})


@never_cache
@login_required(login_url='login')
@page_permission_required('view_dyecontrol')
@require_GET
def parameter_comparison(request):
	if request.GET.get('options') == '1':
		return JsonResponse(read_comparison_options())
	groups = [list(dict.fromkeys(value for value in request.GET.getlist(key) if value.strip()))
		for key in ('machine', 'product', 'parameter')]
	try:
		start = datetime.strptime(request.GET.get('start', ''), '%Y-%m-%dT%H:%M')
		end_exclusive = datetime.strptime(request.GET.get('end', ''), '%Y-%m-%dT%H:%M') + timedelta(minutes=1)
	except (ValueError, OverflowError):
		return JsonResponse({'error': '请输入有效的开始和结束时间。'}, status=400)
	if not datetime(1753, 1, 1) <= start < end_exclusive:
		return JsonResponse({'error': '请选择有效的时间范围，开始时间不能晚于结束时间。'}, status=400)
	if not all(groups) or sum(map(len, groups)) > 900:
		return JsonResponse({'error': '请选择有效的机器、产品名称和参数。'}, status=400)
	try:
		return JsonResponse(read_parameter_comparison(*groups, start=start, end_exclusive=end_exclusive))
	except ValueError as error:
		return JsonResponse({'error': str(error)}, status=400)


@never_cache
@login_required(login_url='login')
@page_permission_required('view_dyecontrol')
@require_GET
def dyecontrol_inspection_history(request):
	if 'record_id' in request.GET:
		try:
			record_id = int(request.GET['record_id'])
		except ValueError:
			record_id = 0
		if not 1 <= record_id <= 9223372036854775807:
			return JsonResponse({'error': 'Invalid record id.'}, status=400)
		return JsonResponse({'records': read_inspection_details(record_id)})
	try:
		start = datetime.strptime(request.GET.get('start') or '1753-01-01T00:00', '%Y-%m-%dT%H:%M')
		end = datetime.strptime(request.GET.get('end') or '9999-12-31T23:59', '%Y-%m-%dT%H:%M').replace(second=59, microsecond=997000)
		page = int(request.GET.get('page', '1'))
	except ValueError:
		return JsonResponse({'error': 'Invalid time range or page.'}, status=400)
	machine, batch_no = [list(dict.fromkeys(value.strip() for value in request.GET.getlist(key) if value.strip())) for key in ('machine', 'batch_no')]
	if (not datetime(1753, 1, 1) <= start <= end or not 1 <= page <= 100000 or len(machine) + len(batch_no) > 900
			or any(len(value) > 20 for value in machine) or any(len(value) > 100 for value in batch_no)):
		return JsonResponse({'error': 'Invalid inspection filters.'}, status=400)
	data = read_inspection_history(start, end, machine, batch_no, page)
	if request.GET.get('options') == '1':
		data['options'] = read_inspection_options()
	return JsonResponse(data)
