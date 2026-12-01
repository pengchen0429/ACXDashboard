import sqlite3
from contextlib import closing
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from .views import TRACE_OUTPUT_SQL, production_day_start, trace_with_theory


@override_settings(ALLOWED_HOSTS=['testserver'])
class TraceOutputTests(SimpleTestCase):
	@override_settings(AUTHENTICATION_BACKENDS=['django.contrib.auth.backends.ModelBackend'])
	def test_anonymous_can_view_dashboard_but_not_manage_schedules(self):
		response = self.client.get(reverse('productionplan'))
		self.assertContains(response, f'data-trace-url="{reverse("productionplan-trace-output")}"')
		self.assertContains(response, 'data-page="productionplan"')
		self.assertNotContains(response, 'data-page="production-time"')
		for send in (self.client.get, self.client.post):
			schedule_url = reverse('production-time')
			self.assertRedirects(send(schedule_url), f'{reverse("login")}?next={schedule_url}', fetch_redirect_response=False)

	def test_writes_and_invalid_dates_do_not_query_database(self):
		url = reverse('productionplan-trace-output')
		with patch('apps.productionplan.views.connections') as connections:
			self.assertEqual(self.client.post(url).status_code, 405)
			for start, end in (('', '2026-11-24'), ('2026-11-25', '2026-11-24'), ('2026-10-01', '2026-11-24')):
				self.assertEqual(self.client.get(url, {'start': start, 'end': end}).status_code, 400)
			connections.__getitem__.assert_not_called()

	def test_reads_mesaq_with_inclusive_selected_end_date(self):
		cursor = MagicMock()
		cursor.fetchall.return_value = [
			(date(2026, 11, 18), 'P20AAYYYY000J', 'LOOM055', '7.25', Decimal('35800.125'), 'repair'),
			(date(2026, 11, 18), 'P20AAYYYY000J', 'LOOM055', '7.25', Decimal('60'), 'equipment'),
			(date(2026, 11, 19), 'P20AAYYYY000J', 'LOOM055', '7.25', Decimal('100'), None),
		]
		with patch('apps.productionplan.views.connections') as connections, \
				patch('apps.productionplan.views.MachineInfo.objects') as machines, \
				patch('apps.productionplan.views.ProductionPlanTime.objects') as schedules:
			connections['mesaq'].cursor.return_value.__enter__.return_value = cursor
			machines.filter.return_value.values_list.return_value = [('LOOM055', 'ND', ' SeatBelt ')]
			opening = production_day_start(date(2026, 11, 18))
			schedules.filter.return_value.values_list.return_value = [('LOOM055', opening, opening + timedelta(minutes=145))]
			response = self.client.get(reverse('productionplan-trace-output'), {'start': '2026-11-18', 'end': '2026-11-24'})
		cursor.execute.assert_called_once_with(TRACE_OUTPUT_SQL, [date(2026, 11, 18), date(2026, 11, 25)])
		schedules.filter.assert_called_once_with(site='ACX', opentime__lt=production_day_start(date(2026, 11, 25)), endtime__gt=opening)
		self.assertEqual(response.status_code, 200)
		machine = {'product': 'P20AAYYYY000J', 'machine': 'LOOM055', 'machine_type': 'ND', 'line_type': 'seatbelt'}
		self.assertJSONEqual(response.content, {
			'theory_missing_days': 0,
			'rows': [{**machine, 'quantity': '35960.125', 'theory': '680', 'reasons': ['equipment', 'repair']}],
			'daily_rows': [
				{**machine, 'day': '2026-11-18', 'quantity': '35860.125', 'theory': '680', 'reasons': ['equipment', 'repair']},
				{**machine, 'day': '2026-11-19', 'quantity': '100', 'theory': None, 'reasons': []},
			],
		})

	def test_aggregates_dayqty_by_product_number_and_equipment_name(self):
		with closing(sqlite3.connect(':memory:')) as database:
			database.executescript('''
				CREATE TABLE tabWorkDayRpt (RecDate, EquipNo, DuctID, DayQty);
				CREATE TABLE tabEquipment (equipNo, equipName, xflag);
				CREATE TABLE tabProduct (ID, ProductNO, Factered);
				CREATE TABLE tabEquipType (id, LineName);
				INSERT INTO tabEquipment VALUES ('E1', ' LOOM055 ', 1), ('E2', 'DYE001', 2);
				INSERT INTO tabProduct VALUES (1, ' P20AAYYYY000J ', '7.25'), (2, 'OTHER', '6.4');
				INSERT INTO tabEquipType VALUES (1, 'WEAV'), (2, 'DYE');
				INSERT INTO tabWorkDayRpt VALUES
					('2026-11-17', 'E1', 1, 999),
					('2026-11-18', 'E1', 1, 100.5),
					('2026-11-24 23:59:59', 'E1', 1, 200),
					('2026-11-25', 'E1', 1, 999),
					('2026-11-20', 'E1', 2, 0),
					('2026-11-20', 'E1', 2, NULL),
					('2026-11-20', 'E2', 1, 999);
				ALTER TABLE tabWorkDayRpt ADD Matter;
				UPDATE tabWorkDayRpt SET Matter = ' 0 ' WHERE DayQty = 100.5;
				UPDATE tabWorkDayRpt SET Matter = ' repair ' WHERE DayQty = 200;
			''')
			rows = database.execute(TRACE_OUTPUT_SQL.replace('%s', '?'), ['2026-11-18', '2026-11-25']).fetchall()
		self.assertCountEqual(rows, [
			('2026-11-18', 'P20AAYYYY000J', 'LOOM055', '7.25', 100.5, None),
			('2026-11-24 23:59:59', 'P20AAYYYY000J', 'LOOM055', '7.25', 200, 'repair'),
			('2026-11-20', 'OTHER', 'LOOM055', '6.4', 0, None),
		])

	def test_theory_splits_production_days_and_applies_each_speed(self):
		day = date(2026, 11, 18)
		next_day = day + timedelta(days=1)
		opening = production_day_start(day)
		midpoint = production_day_start(next_day)
		closing = production_day_start(next_day + timedelta(days=1))
		rows, daily_rows, missing = trace_with_theory([
			(day, 'P3067YYYY000A', 'LOOM001', '6.4', Decimal(1), None),
			(next_day, 'OTHER', 'LOOM001', '6.4', Decimal(2), None),
			(next_day, 'OTHER', 'LOOM002', '6.4', Decimal(3), None),
		], [
			('LOOM001', midpoint - timedelta(hours=1), midpoint + timedelta(hours=1)),
			('LOOM002', closing - timedelta(hours=1), closing + timedelta(hours=1)),
		], {'loom001': 'ND', 'loom002': 'SD'}, opening, closing)
		self.assertEqual([row['theory'] for row in rows], [Decimal('450'), Decimal('318.75'), Decimal('337.5')])
		self.assertEqual([row['day'] for row in daily_rows], [day.isoformat(), next_day.isoformat(), next_day.isoformat()])
		self.assertEqual(missing, 0)

	def test_theory_omits_ambiguous_missing_and_invalid_inputs(self):
		day = date(2026, 11, 18)
		opening = production_day_start(day)
		closing = production_day_start(day + timedelta(days=1))
		rows, daily_rows, missing = trace_with_theory([
			(day, 'FIRST', 'LOOM001', '6.4', Decimal(10), None),
			(day, 'SECOND', 'LOOM001', '6.4', Decimal(20), None),
			(day, 'FIRST', 'LOOM002', '0', Decimal(30), None),
			(day, 'FIRST', 'LOOM004', '6.4', Decimal(40), None),
		], [(machine, opening, closing) for machine in ('LOOM001', 'LOOM002', 'LOOM003', 'LOOM004')],
			{'loom001': 'ND', 'loom002': 'ND', 'loom003': 'ND'}, opening, closing)
		self.assertEqual(missing, 4)
		self.assertTrue(all(row['theory'] is None for row in rows))
		self.assertTrue(all(row['theory'] is None for row in daily_rows))
		self.assertEqual(sum(row['quantity'] for row in rows), 100)
