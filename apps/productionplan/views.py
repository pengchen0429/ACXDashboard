import logging
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from django import forms
from django.core import signing
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import DatabaseError, connection, connections, transaction
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from .models import MachineInfo, ProductionPlanTime, ShiftList


logger = logging.getLogger(__name__)

TRACE_OUTPUT_SQL = '''
SELECT a.RecDate, LTRIM(RTRIM(e.ProductNO)), LTRIM(RTRIM(b.equipName)), e.Factered,
	   SUM(CAST(a.DayQty AS DECIMAL(28, 6))), NULLIF(NULLIF(LTRIM(RTRIM(a.Matter)), ''), '0')
FROM tabWorkDayRpt a
JOIN tabEquipment b ON a.EquipNo = b.equipNo
JOIN tabProduct e ON a.DuctID = e.ID
WHERE a.RecDate >= %s AND a.RecDate < %s
  AND EXISTS (SELECT 1 FROM tabEquipType c WHERE c.id = b.xflag AND c.LineName = 'WEAV')
  AND NULLIF(LTRIM(RTRIM(e.ProductNO)), '') IS NOT NULL
  AND a.DayQty IS NOT NULL
GROUP BY a.RecDate, LTRIM(RTRIM(e.ProductNO)), LTRIM(RTRIM(b.equipName)), e.Factered,
		 NULLIF(NULLIF(LTRIM(RTRIM(a.Matter)), ''), '0')
'''


def production_day_start(day):
	return timezone.make_aware(datetime.combine(day, time(8, 30)))


def trace_with_theory(trace_rows, schedules, machine_types, opening, closing):
	daily_rows = {}
	quantities_by_density = {}
	for reported, product, machine, density, quantity, reason in trace_rows:
		day = reported.date() if isinstance(reported, datetime) else reported
		key = day, product, machine
		row = daily_rows.setdefault(key, {
			'day': day.isoformat(), 'product': product, 'machine': machine,
			'machine_type': machine_types.get((machine or '').casefold()),
			'quantity': Decimal(0), 'theory': None, 'reasons': set(),
		})
		row['quantity'] += quantity
		if reason:
			row['reasons'].add(reason)
		density_key = key, density
		quantities_by_density[density_key] = quantities_by_density.get(density_key, Decimal(0)) + quantity

	products_by_day = {}
	for (key, density), quantity in quantities_by_density.items():
		day, _, machine = key
		if machine and quantity > 0:
			products_by_day.setdefault((machine.casefold(), day), set()).add((key, density))

	minutes_by_day = {}
	for machine, start, end in schedules:
		start, end = max(timezone.localtime(start), opening), min(timezone.localtime(end), closing)
		while start < end:
			day = start.date() - timedelta(days=1) if start.time() < time(8, 30) else start.date()
			stop = min(end, production_day_start(day + timedelta(days=1)))
			key = machine.strip().casefold(), day
			minutes_by_day[key] = minutes_by_day.get(key, Decimal(0)) + Decimal(str((stop - start).total_seconds())) / 60
			start = stop

	missing_days = 0
	for (machine, day), minutes in minutes_by_day.items():
		products = products_by_day.get((machine, day), set())
		machine_type = machine_types.get(machine)
		if len(products) != 1 or not machine_type:
			missing_days += 1
			continue
		(key, density), = products
		try:
			density = Decimal(str(density))
			if not density.is_finite() or density <= 0:
				raise InvalidOperation
		except InvalidOperation:
			missing_days += 1
			continue
		speed = 2400 if key[1] == 'P3067YYYY000A' else 1700 if machine_type == 'ND' else 1800
		daily_rows[key]['theory'] = Decimal(0) + speed * minutes * 2 / density / 100

	rows = {}
	for daily in daily_rows.values():
		key = daily['product'], daily['machine']
		row = rows.setdefault(key, {
			'product': daily['product'], 'machine': daily['machine'], 'machine_type': daily['machine_type'],
			'quantity': Decimal(0), 'theory': None, 'reasons': set(),
		})
		row['quantity'] += daily['quantity']
		row['reasons'].update(daily['reasons'])
		if daily['theory'] is not None:
			row['theory'] = (row['theory'] or Decimal(0)) + daily['theory']
	for row in (*rows.values(), *daily_rows.values()):
		row['reasons'] = sorted(row['reasons'])
	return list(rows.values()), list(daily_rows.values()), missing_days


@never_cache
@require_GET
def trace_output(request):
	try:
		raw_start, raw_end = request.GET.get('start', ''), request.GET.get('end', '')
		if 'T' in raw_start and 'T' in raw_end:
			start_at = datetime.strptime(raw_start, '%Y-%m-%dT%H:%M')
			end_at = datetime.strptime(raw_end, '%Y-%m-%dT%H:%M')
			if not timedelta(0) < end_at - start_at <= timedelta(days=31):
				raise ValueError
			start = start_at.date() + timedelta(days=start_at.time() > time(8, 30))
			end_exclusive = end_at.date() - timedelta(days=end_at.time() < time(8, 30))
			if start >= end_exclusive:
				return JsonResponse({'rows': [], 'daily_rows': [], 'theory_missing_days': 0})
		else:
			start = date.fromisoformat(raw_start)
			end = date.fromisoformat(raw_end)
			if not 0 <= (end - start).days < 31:
				raise ValueError
			end_exclusive = end + timedelta(days=1)
		opening, closing = production_day_start(start), production_day_start(end_exclusive)
	except (ValueError, OverflowError):
		return JsonResponse({'error': 'Invalid date range (maximum 31 days).'}, status=400)

	try:
		with connections['mesaq'].cursor() as cursor:
			cursor.execute(TRACE_OUTPUT_SQL, [start, end_exclusive])
			trace_rows = cursor.fetchall()
		machines = MachineInfo.objects.filter(site='ACX', area_name__iexact='weaving').values_list('line_name', 'machin_type', 'line_type')
		types_by_machine = {}
		line_types_by_machine = {}
		for machine, machine_type, line_type in machines:
			key = machine.strip().casefold()
			types_by_machine.setdefault(key, set()).add(machine_type.strip().upper())
			line_types_by_machine.setdefault(key, set()).add(line_type.strip().casefold())
		machine_types = {machine: next(iter(types)) for machine, types in types_by_machine.items() if len(types) == 1}
		line_types = {machine: next(iter(types)) for machine, types in line_types_by_machine.items() if len(types) == 1}
		schedules = ProductionPlanTime.objects.filter(
			site='ACX', opentime__lt=closing, endtime__gt=opening,
		).values_list('line_name', 'opentime', 'endtime')
		rows, daily_rows, missing_days = trace_with_theory(trace_rows, schedules, machine_types, opening, closing)
		for row in (*rows, *daily_rows):
			row['line_type'] = line_types.get((row['machine'] or '').casefold())
	except DatabaseError:
		logger.exception('Could not load production plan trace output')
		return JsonResponse({'error': 'Trace output unavailable.'}, status=503)

	return JsonResponse({'rows': rows, 'daily_rows': daily_rows, 'theory_missing_days': missing_days})


CUSTOM_SHIFT = '自定义'


class ProductionTimeForm(forms.Form):
	lines = forms.MultipleChoiceField(label='织机', widget=forms.CheckboxSelectMultiple)
	shift = forms.ChoiceField(label='班次', required=False)
	opentime = forms.DateTimeField(label='开机时间', widget=forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}))
	endtime = forms.DateTimeField(label='停机时间', widget=forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}))


class NewProductionTimeForm(ProductionTimeForm):
	openday = forms.DateField(label='开机日期', widget=forms.DateInput(attrs={'type': 'date'}))
	endday = forms.DateField(label='停机日期', widget=forms.DateInput(attrs={'type': 'date'}))

	def __init__(self, data=None, **kwargs):
		super().__init__(data, **kwargs)
		self.use_shift_dates = bool(data and data.get('shift'))
		for name in ('openday', 'endday') if not self.use_shift_dates else ('opentime', 'endtime'):
			self.fields[name].required = False
			self.fields[name].disabled = True


def shift_window(day, shift):
	opening, closing = (time.fromisoformat(value.strip()) for value in shift.shifttime.split('~'))
	end_day = day if closing > opening else day + timedelta(days=1)
	return tuple(timezone.make_aware(datetime.combine(day if index == 0 else end_day, value)) for index, value in enumerate((opening, closing)))


def shift_window_for_start(start, shift):
	local_start = timezone.localtime(start)
	opening, closing = shift_window(local_start.date(), shift)
	if local_start < opening:
		return shift_window(local_start.date() - timedelta(days=1), shift)
	return opening, closing


def production_date(moment):
	local = timezone.localtime(moment)
	return local.date() - timedelta(days=local.time() < time(8, 30))


def lock_schedule_writes():
	if connection.vendor == 'microsoft':
		with connection.cursor() as cursor:
			cursor.execute('SELECT TOP (1) id FROM [dbo].[productionplantime] WITH (TABLOCKX, HOLDLOCK)')
			cursor.fetchall()


def weekly_copy_preview(schedule, source, target, lines):
	opening, closing = production_day_start(source), production_day_start(source + timedelta(days=7))
	shift_by = target - source
	plans = list(schedule.filter(line_name__in=lines, opentime__gte=opening, opentime__lt=closing)
		.order_by('line_name', 'opentime', 'pk').values_list('line_name', 'shift', 'opentime', 'endtime'))
	rows = [
		{'line': line, 'shift': shift, 'start': timezone.localtime(start) + shift_by,
		 'end': timezone.localtime(end) + shift_by, 'conflicts': []}
		for line, shift, start, end in plans if start < end
	]
	if not rows:
		return rows
	occupied = {}
	for line, start, end in schedule.filter(line_name__in=lines, opentime__lt=max(row['end'] for row in rows),
			endtime__gt=min(row['start'] for row in rows)).values_list('line_name', 'opentime', 'endtime'):
		occupied.setdefault(line, []).append((start, end))
	for row in rows:
		row['conflicts'] = [(start, end) for start, end in occupied.get(row['line'], ())
		                    if start < row['end'] and end > row['start']]
		occupied.setdefault(row['line'], []).append((row['start'], row['end']))
	return rows


@never_cache
@login_required(login_url='login')
@require_http_methods(['GET', 'POST'])
def production_time(request):
	shifts = list(ShiftList.objects.order_by('id'))
	today = production_date(timezone.now())
	try:
		day = date.fromisoformat(request.GET['day']) if 'day' in request.GET else today
		end_day = date.fromisoformat(request.GET.get('end_day', day.isoformat()))
		if end_day < day:
			raise ValueError
		edit_id = forms.IntegerField(min_value=1, max_value=2147483647, required=False).clean(request.GET.get('edit'))
		opening = production_day_start(day)
		query_end = production_day_start(end_day + timedelta(days=1))
	except (forms.ValidationError, ValueError, OverflowError):
		return render(request, 'productionplan/productiontime.html', {'page_error': '查询日期或排程编号无效。'}, status=400)

	weaving_lines = {}
	for site, line in MachineInfo.objects.filter(area_name__iexact='weaving').values_list('site', 'line_name').distinct():
		if site and line.strip():
			weaving_lines.setdefault(site, set()).add(line)
	lines_by_site = {
		site: sorted(weaving_lines[site])
		for site in sorted(weaving_lines)
	} or {'ACX': []}
	default_site = 'ACX' if 'ACX' in lines_by_site else next(iter(lines_by_site))
	selected_site = request.GET.get('site', default_site)
	if selected_site not in lines_by_site:
		return render(request, 'productionplan/productiontime.html', {'page_error': '查询工厂无效。'}, status=400)
	lines = lines_by_site[selected_site]
	schedule = ProductionPlanTime.objects.filter(site=selected_site, line_name__in=lines)
	visible = schedule.filter(opentime__lt=query_end, endtime__gt=opening)
	requested_lines = set(request.GET.getlist('line'))
	selected_lines = [line for line in lines if line in requested_lines]
	filters = {'day': day.isoformat(), 'end_day': end_day.isoformat(), 'site': selected_site}
	if selected_lines:
		filters['line'] = selected_lines
	plans = visible.filter(line_name__in=selected_lines) if selected_lines else visible
	page_url = f'{reverse("production-time")}?{urlencode(filters, doseq=True)}'
	week_start = today - timedelta(days=today.weekday())
	shortcuts = [
		(label, f'{reverse("production-time")}?{urlencode(dict(filters, day=start.isoformat(), end_day=stop.isoformat()), doseq=True)}')
		for label, start, stop in (
			('今天', today, today), ('本周', week_start, week_start + timedelta(days=6)),
			('上周', week_start - timedelta(days=7), week_start - timedelta(days=1)),
		)
	]
	paginator = Paginator(plans.order_by('line_name', 'opentime', 'id'), 25)
	plans_page = paginator.get_page(request.GET.get('page'))
	return_url = f'{page_url}&page={plans_page.number}' if plans_page.number > 1 else page_url
	can_add = request.user.has_perm('productionplan.add_productionplantime')
	can_edit = request.user.has_perm('productionplan.change_productionplantime')
	can_delete = request.user.has_perm('productionplan.delete_productionplantime')
	copy_context = {'source': week_start - timedelta(days=7), 'target': week_start, 'lines': selected_lines}
	copy_action = request.POST.get('action') in ('copy_preview', 'copy_confirm') if request.method == 'POST' else False
	if copy_action:
		if not can_add:
			raise PermissionDenied
		confirm = request.POST['action'] == 'copy_confirm'
		copy_context = {'source': request.POST.get('source_week', ''), 'target': request.POST.get('target_week', ''),
		                'lines': sorted(set(request.POST.getlist('copy_lines')))}
		try:
			source = date.fromisoformat(copy_context['source'])
			target = date.fromisoformat(copy_context['target'])
			if source == target or source.weekday() or target.weekday():
				raise ValueError
			source + timedelta(days=7)
			target + timedelta(days=7)
		except (ValueError, OverflowError):
			copy_context['error'] = '请选择两个不同周的周一。'
		else:
			chosen_lines = copy_context['lines']
			if not chosen_lines or not set(chosen_lines).issubset(lines):
				copy_context['error'] = '请选择当前工厂的织机。'
			else:
				with transaction.atomic():
					if confirm:
						lock_schedule_writes()
					rows = weekly_copy_preview(schedule, source, target, chosen_lines)
					copy_context['rows'] = rows
					if not rows:
						copy_context['error'] = '来源周没有所选织机的排程。'
					elif any(row['conflicts'] for row in rows):
						copy_context['error'] = '目标周有重叠排程，本批不会写入。'
					else:
						snapshot = [selected_site, source.isoformat(), target.isoformat(), chosen_lines, [
							[row['line'], row['shift'], row['start'].isoformat(), row['end'].isoformat()] for row in rows
						]]
						if confirm:
							try:
								previous = signing.loads(request.POST.get('copy_token', ''), salt='schedule-week-copy', max_age=900)
							except signing.BadSignature:
								previous = None
							if previous == snapshot:
								ProductionPlanTime.objects.bulk_create([
									ProductionPlanTime(site=selected_site, line_name=row['line'], shift=row['shift'], opentime=row['start'], endtime=row['end'])
									for row in rows
								])
								location = urlencode({'site': selected_site, 'day': target.isoformat(), 'end_day': (target + timedelta(days=6)).isoformat(), 'line': chosen_lines, 'result': 'copied'}, doseq=True)
								return redirect(f'{reverse("production-time")}?{location}')
							copy_context['error'] = '预览已过期或排程已变更，请核对新预览后再确认。'
						copy_context['token'] = signing.dumps(snapshot, salt='schedule-week-copy', compress=True)
	if request.method == 'POST' and request.POST.get('action') == 'bulk_delete':
		if not can_delete:
			raise PermissionDenied
		id_field = forms.IntegerField(min_value=1, max_value=2147483647)
		try:
			plan_ids = {id_field.clean(value) for value in request.POST.getlist('plan_ids')}
		except forms.ValidationError:
			return HttpResponseBadRequest('排程编号无效。')
		if not plan_ids:
			return HttpResponseBadRequest('请选择要取消的排程。')
		with transaction.atomic():
			deleted, _ = plans.filter(pk__in=plan_ids).delete()
			if deleted != len(plan_ids):
				transaction.set_rollback(True)
				return render(request, 'productionplan/productiontime.html', {
					'page_error': '部分排程已变更或不在当前筛选范围，未取消任何排程。',
					'return_url': return_url,
				}, status=400)
		return redirect(return_url + '&result=bulk-deleted')
	if edit_id and not (can_edit or can_delete):
		raise PermissionDenied
	editing = get_object_or_404(visible, pk=edit_id) if edit_id else None
	can_save = can_edit if editing else can_add
	editor_shift = next((shift for shift in shifts if shift.shift == editing.shift), None) if editing and editing.shift != CUSTOM_SHIFT else None
	editor_day = None
	if editing and editor_shift:
		try:
			editor_opening, _ = shift_window_for_start(editing.opentime, editor_shift)
			editor_day = editor_opening.date()
		except (ValueError, OverflowError):
			editor_shift = None
	form_class = ProductionTimeForm if editing else NewProductionTimeForm
	form = form_class(initial={
		'lines': [editing.line_name] if editing else [],
		'opentime': editing.opentime if editing else None,
		'endtime': editing.endtime if editing else None,
	})
	if request.method == 'POST' and not copy_action:
		action = request.POST.get('action')
		if action == 'delete':
			if not (editing and can_delete):
				raise PermissionDenied
			visible.filter(pk=editing.pk).delete()
			return redirect(return_url + '&result=deleted')
		if action != 'save':
			return HttpResponseBadRequest()
		if not can_save:
			raise PermissionDenied
		form = form_class(request.POST)
	form.fields['lines'].choices = [(line, line) for line in lines]
	shift_options = {str(shift.pk): shift for shift in shifts}
	if editing:
		del form.fields['shift']
	else:
		form.fields['shift'].choices = [('', '选择班次')] + [
			(shift_id, f'{shift.shift} · {shift.shifttime}') for shift_id, shift in shift_options.items()
		]
	if request.method == 'POST' and not copy_action and form.is_valid():
		chosen = list(dict.fromkeys(form.cleaned_data['lines']))
		start, end = form.cleaned_data['opentime'], form.cleaned_data['endtime']
		saving_shift = None if editing else shift_options.get(form.cleaned_data['shift'])
		if saving_shift:
			start_day, stop_day = form.cleaned_data['openday'], form.cleaned_data['endday']
			if stop_day < start_day:
				form.add_error('endday', '停机日期不能早于开机日期。')
			else:
				try:
					start, end = shift_window(start_day, saving_shift)
					if stop_day > start_day:
						end = timezone.make_aware(datetime.combine(stop_day, end.time()))
					if start >= end:
						form.add_error('endday', '停机时间必须晚于开机时间。')
				except (ValueError, OverflowError):
					form.add_error(None, '班次时间配置无效，无法保存排程。')
		elif start >= end:
			form.add_error('endtime', '停机时间必须晚于开机时间。')
		if editing and len(chosen) != 1:
			form.add_error('lines', '编辑时只能选择一台织机。')
		if not form.errors:
			with transaction.atomic():
				lock_schedule_writes()
				conflicts = schedule.filter(line_name__in=chosen, opentime__lt=end, endtime__gt=start)
				if editing:
					conflicts = conflicts.exclude(pk=editing.pk)
				busy = sorted(set(conflicts.values_list('line_name', flat=True)))
				if busy:
					form.add_error('lines', '以下织机已有重叠安排：' + '、'.join(busy))
				elif editing:
					updated = visible.filter(pk=editing.pk).update(line_name=chosen[0], opentime=start, endtime=end, update_time=timezone.now())
					if updated:
						if request.POST.get('quick_edit') or not (start < query_end and end > opening):
							saved_day = production_date(start).isoformat()
							location = urlencode({'day': saved_day, 'end_day': saved_day, 'site': selected_site, 'line': chosen[0], 'result': 'saved', 'saved_plan': editing.pk})
							return redirect(f'{reverse("production-time")}?{location}#saved-plan')
						return redirect(return_url + '&result=saved')
					form.add_error(None, '该排程已变更，请重新打开后编辑。')
				else:
					ProductionPlanTime.objects.bulk_create([
						ProductionPlanTime(site=selected_site, line_name=line, opentime=start, endtime=end, shift=saving_shift.shift if saving_shift else CUSTOM_SHIFT)
						for line in chosen
					])
					return redirect(return_url + '&result=saved')

	return render(request, 'productionplan/productiontime.html', {
		'day': day, 'end_day': end_day, 'editor_day': editor_day, 'editor_shift': editor_shift,
		'form': form, 'editing': editing, 'return_url': return_url, 'can_save': can_save,
		'can_edit': can_edit, 'can_manage': can_edit or can_delete, 'can_delete': can_delete,
		'plans': plans_page.object_list, 'plans_page': plans_page, 'page_url': page_url,
		'page_numbers': paginator.get_elided_page_range(plans_page.number), 'line_count': len(lines),
		'lines_by_site': lines_by_site, 'selected_site': selected_site, 'selected_lines': selected_lines,
		'result': request.GET.get('result'), 'shortcuts': shortcuts, 'saved_plan': request.GET.get('saved_plan'),
		'can_copy': can_add, 'copy': copy_context, 'copy_open': copy_action, 'site_lines': lines,
	})
