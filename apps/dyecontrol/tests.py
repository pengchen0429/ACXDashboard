from unittest.mock import Mock, call, patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from common.db import FinsWordReader
from config.urls import urlpatterns as project_urlpatterns

from .models import ParameterConfig


urlpatterns = [pattern for pattern in project_urlpatterns if str(pattern.pattern) != 'dyecontrol/']


class DyecontrolNavigationTests(SimpleTestCase):
	@override_settings(ROOT_URLCONF=__name__)
	def test_missing_route_does_not_break_navigation_with_permission(self):
		html = render_to_string('base.html', {'perms': {'accounts': {'view_dyecontrol': True}}})
		self.assertNotIn('data-page="dyecontrol"', html)

	def test_registered_route_is_shown_with_permission(self):
		html = render_to_string('base.html', {'perms': {'accounts': {'view_dyecontrol': True}}})
		self.assertIn('href="/dyecontrol/" data-page="dyecontrol"', html)

	def test_registered_route_is_hidden_without_permission(self):
		html = render_to_string('base.html', {'perms': {'accounts': {'view_dyecontrol': False}}})
		self.assertNotIn('data-page="dyecontrol"', html)


class DyecontrolAccessTests(TestCase):
	def test_anonymous_without_permission_redirects_to_login(self):
		self.assertRedirects(
			self.client.get(reverse('dyecontrol')),
			reverse('login') + '?next=' + reverse('dyecontrol'),
		)

	def test_authenticated_without_permission_is_denied_and_navigation_hidden(self):
		user = get_user_model().objects.create_user(username='dyecontrol-denied')
		self.client.force_login(user)
		self.assertEqual(self.client.get(reverse('dyecontrol')).status_code, 403)
		self.assertNotContains(self.client.get(reverse('dashboard')), 'data-page="dyecontrol"')

	def test_granted_user_can_open_page_and_see_navigation(self):
		user = get_user_model().objects.create_user(username='dyecontrol-reader')
		user.user_permissions.add(Permission.objects.get(
			content_type__app_label='accounts', codename='view_dyecontrol',
		))
		self.client.force_login(user)
		response = self.client.get(reverse('dyecontrol'))
		self.assertEqual(response.status_code, 200)
		self.assertTemplateUsed(response, 'dyecontrol/vue_page.html')
		self.assertContains(response, 'id="dyecontrol-mount"')
		self.assertContains(response, 'data-overview-url="/dyecontrol/overview/"')
		self.assertContains(response, '<script type="module" src="/static/vue/dyecontrol/dyecontrol.js"></script>', html=True)
		self.assertContains(response, '/static/vue/dyecontrol/dyecontrol.css')
		self.assertNotContains(response, '/static/js/dyecontrol.js')
		self.assertContains(self.client.get(reverse('dashboard')), 'data-page="dyecontrol"')

	def test_superuser_can_open_page_and_see_navigation(self):
		user = get_user_model().objects.create_superuser(username='dyecontrol-admin', password='test-only')
		self.client.force_login(user)
		self.assertEqual(self.client.get(reverse('dyecontrol')).status_code, 200)
		self.assertContains(self.client.get(reverse('dashboard')), 'data-page="dyecontrol"')


@patch('apps.dyecontrol.services.FinsWordReader')
class DyecontrolOverviewTests(TestCase):
	def setUp(self):
		self.url = reverse('dyecontrol-overview')
		self.user = get_user_model().objects.create_user(username='overview-reader')

	def grant_access(self):
		self.user.user_permissions.add(Permission.objects.get(
			content_type__app_label='accounts', codename='view_dyecontrol',
		))
		self.client.force_login(self.user)

	def test_requires_login_and_page_permission_and_allows_only_get(self, factory):
		self.assertEqual(self.client.get(self.url).status_code, 302)
		self.client.force_login(self.user)
		self.assertEqual(self.client.get(self.url).status_code, 403)
		self.grant_access()
		self.assertEqual(self.client.post(self.url).status_code, 405)
		factory.assert_not_called()

	def test_one_point_per_row_including_duplicate_addresses_and_new_records(self, factory):
		self.grant_access()
		new_point = ParameterConfig.objects.create(
			machine='GOD', item_no='TEST', item_name='New point', plc_address='D100',
			data_type='BCD', scale_factor='0.0100',
		)
		reader = factory.return_value.__enter__.return_value
		reader.read.return_value = 850
		reader.read_ascii.side_effect = ['2611nan26', '7075BLK060', '2611god26', '']
		response = self.client.get(self.url)
		self.assertEqual(response.status_code, 200)
		self.assertIn('no-store', response.headers['Cache-Control'])
		points = response.json()['points']
		self.assertEqual(len(points), 113)
		self.assertEqual(points[0]['value'], '85.0000')
		self.assertEqual(points[-1]['id'], str(new_point.pk))
		self.assertEqual(points[-1]['value'], '8.5000')
		self.assertEqual(points[4]['read_status'], 'UNSUPPORTED')
		self.assertIsNone(points[4]['value'])
		self.assertIn(call('D496', 'UINT'), reader.read.call_args_list)
		self.assertEqual(reader.read.call_count, 76)
		self.assertEqual(reader.read_ascii.call_args_list, [call('D2000', 9), call('D412', 10)] * 2)
		self.assertEqual(
			[(point['machine'], point['address'], point['value']) for point in points if point['data_type'] == 'ASCII'],
			[('NAN', 'D2000', '2611nan26'), ('NAN', 'D412', '7075BLK060'),
			 ('GOD', 'D2000', '2611god26'), ('GOD', 'D412', None)],
		)
		self.assertEqual(factory.call_args_list, [
			call('10.125.176.36', destination_node=20, timeout=3),
			call('10.125.176.35', destination_node=10, timeout=3),
		])

	def test_timeout_preserves_already_read_values_and_skips_unlisted_machine(self, factory):
		self.grant_access()
		row = ParameterConfig.objects.get(pk=54)
		row.machine = 'UNKNOWN'
		row.save(update_fields=['machine'])
		reader = factory.return_value.__enter__.return_value
		reader.read.side_effect = [850, TimeoutError(), ValueError(), TimeoutError()]
		points = self.client.get(self.url).json()['points']
		self.assertEqual(reader.read.call_count, 4)
		self.assertEqual(points[0]['value'], '85.0000')
		self.assertEqual(points[1]['read_status'], 'UNAVAILABLE')
		self.assertEqual(points[53]['read_status'], 'NOT_CONFIGURED')
		self.assertEqual(points[54]['read_status'], 'READ_ERROR')
		self.assertIsNone(points[54]['value'])
		reader.read_ascii.assert_not_called()


class FinsAsciiReadTests(SimpleTestCase):
	def test_exact_word_count_and_high_byte_first_text(self):
		reader = FinsWordReader('192.0.2.10')
		reader.connection = Mock()
		header = bytes(10) + bytes.fromhex('01010000')
		reader.connection.memory_area_read.return_value = header + b'2611nan26\xff'
		self.assertEqual(reader.read_ascii('D2000', 9), '2611nan26')
		self.assertEqual(reader.connection.memory_area_read.call_args.args[1:], (bytes.fromhex('07d000'), 5))
		reader.connection.memory_area_read.return_value = header + b'7075BLK060'
		self.assertEqual(reader.read_ascii('D412', 10), '7075BLK060')
		self.assertEqual(reader.connection.memory_area_read.call_args.args[1:], (bytes.fromhex('019c00'), 5))
		reader.connection.memory_area_read.return_value = header + b'ABC  \x00\x00\x00\x00\x00'
		self.assertEqual(reader.read_ascii('D412', 10), 'ABC')
		reader.connection.memory_area_read.return_value = header + b'ABC'
		with self.assertRaises(ValueError):
			reader.read_ascii('D412', 10)
