import re
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal

from django.db import connection, transaction
from django.utils import timezone

from common.db import FinsWordReader

from .models import ParameterConfig


PLC_DEVICES = {'GOD': ('10.125.176.35', 10), 'NAN': ('10.125.176.36', 20)}
WORD_ADDRESS = re.compile(r'D([0-9]{1,5})', re.ASCII)
WORD_TYPES = {'BCD', 'UINT', 'INT', 'WORD'}
ASCII_BYTE_COUNTS = {'D2000': 9, 'D412': 10}


def collect_inspection_records():
	snapshot = read_overview_points()
	collected_at = timezone.localtime(datetime.fromisoformat(snapshot['read_at'])).replace(tzinfo=None)
	window_start = collected_at.replace(minute=collected_at.minute // 10 * 10, second=0, microsecond=0)
	window_end = window_start + timedelta(minutes=10)
	identifiers = defaultdict(dict)
	measurements = defaultdict(list)
	for point in snapshot['points']:
		if point['read_status'] != 'READ_OK':
			continue
		machine = point['machine']
		address = point['address'].strip().upper()
		value = point['value']
		if isinstance(value, str) and address in ('D2000', 'D412'):
			identifiers[machine][address] = value.strip()
		elif isinstance(value, Decimal):
			measurements[machine].append((point['parameter_id'], value))
	counts = dict.fromkeys(PLC_DEVICES, 0)
	if not any(identifiers[machine].get('D2000') for machine in measurements):
		return counts
	with transaction.atomic(), connection.cursor() as cursor:
		if connection.vendor == 'microsoft':
			cursor.execute('''
				DECLARE @lock_result int;
				EXEC @lock_result = sys.sp_getapplock @Resource = 'dyecontrol.inspection',
					@LockMode = 'Exclusive', @LockOwner = 'Transaction', @LockTimeout = 5000;
				SELECT @lock_result;
			''')
			if cursor.fetchone()[0] < 0:
				raise RuntimeError('Could not acquire the inspection collection lock.')
		for machine, points in measurements.items():
			batch_no = identifiers[machine].get('D2000')
			if not batch_no:
				continue
			product_name = identifiers[machine].get('D412') or None
			cursor.execute('''
				SELECT id, product_name FROM batch_info
				WHERE machine = %s AND batch_no = %s AND status = 'RUNNING' AND end_time IS NULL
				ORDER BY id DESC
			''', [machine, batch_no])
			batch = cursor.fetchone()
			if batch is None:
				insert = '''INSERT INTO batch_info (machine, batch_no, product_name, start_time)'''
				if connection.vendor == 'microsoft':
					insert += ' OUTPUT INSERTED.id'
				cursor.execute(insert + ' VALUES (%s, %s, %s, %s)', [machine, batch_no, product_name, collected_at])
				batch_id = cursor.fetchone()[0] if connection.vendor == 'microsoft' else cursor.lastrowid
			else:
				batch_id, existing_product = batch
				if product_name and not existing_product:
					cursor.execute('UPDATE batch_info SET product_name = %s WHERE id = %s', [product_name, batch_id])
			cursor.execute('''
				SELECT parameter_id FROM inspection_record
				WHERE batch_id = %s AND collect_time >= %s AND collect_time < %s
			''', [batch_id, window_start, window_end])
			stored = {row[0] for row in cursor.fetchall()}
			pending = [(batch_id, parameter_id, str(value), collected_at) for parameter_id, value in points if parameter_id not in stored]
			if pending:
				cursor.executemany('''
					INSERT INTO inspection_record (batch_id, parameter_id, actual_value, collect_time)
					VALUES (%s, %s, %s, %s)
				''', pending)
			counts[machine] = len(pending)
	return counts


def read_inspection_history(start, end, machine, batch_no, page):
	page_size = 50
	first_row = (page - 1) * page_size
	conditions = ['record.collect_time >= %s', 'record.collect_time <= %s']
	params = [start, end]
	for field, values in [('machine', machine), ('batch_no', batch_no)]:
		if values:
			values = [values] if isinstance(values, str) else values
			conditions.append(f"batch.{field} IN ({', '.join(['%s'] * len(values))})")
			params.extend(values)
	with connection.cursor() as cursor:
		cursor.execute(f'''
			;WITH grouped AS (
				SELECT MIN(record.id) AS id, record.collect_time, batch.machine,
					NULLIF(TRIM(record.result), '') AS status
				FROM inspection_record AS record
				JOIN batch_info AS batch ON batch.id = record.batch_id
				WHERE {' AND '.join(conditions)}
				GROUP BY record.collect_time, batch.id, batch.machine, NULLIF(TRIM(record.result), '')
			), matching AS (
				SELECT grouped.*, ROW_NUMBER() OVER (ORDER BY collect_time DESC, machine, id) AS row_num FROM grouped
			)
			SELECT CAST(id AS VARCHAR(20)) AS id, collect_time, machine, status
			FROM matching WHERE row_num > %s AND row_num <= %s ORDER BY row_num
		''', [*params, first_row, first_row + page_size + 1])
		columns = [column[0] for column in cursor.description]
		rows = cursor.fetchall()
	return {'records': [dict(zip(columns, row)) for row in rows[:page_size]], 'has_next': len(rows) > page_size}


def read_inspection_options():
	with connection.cursor() as cursor:
		cursor.execute('''SELECT DISTINCT machine, batch_no FROM batch_info AS batch
			WHERE EXISTS (SELECT 1 FROM inspection_record WHERE batch_id = batch.id)''')
		rows = cursor.fetchall()
	return {key: sorted({row[index] for row in rows if row[index]})
		for index, key in enumerate(('machine', 'batch_no'))}


def read_comparison_options():
	with connection.cursor() as cursor:
		cursor.execute('''SELECT DISTINCT machine, product_name FROM batch_info AS batch
			WHERE EXISTS (SELECT 1 FROM inspection_record WHERE batch_id = batch.id)''')
		batches = cursor.fetchall()
		cursor.execute('''SELECT DISTINCT item_name FROM parameter_config AS config
			WHERE EXISTS (SELECT 1 FROM inspection_record WHERE parameter_id = config.id)
			ORDER BY item_name''')
		return {'machine': sorted({row[0] for row in batches if row[0]}),
			'product': sorted({row[1] for row in batches if row[1]}),
			'parameter': [row[0] for row in cursor.fetchall() if row[0]]}


def read_parameter_comparison(machines, products, parameters, start, end_exclusive):
	conditions = ['record.collect_time >= %s AND record.collect_time < %s']
	bindings = [start, end_exclusive]
	for column, values in [('batch.machine', machines), ('batch.product_name', products), ('config.item_name', parameters)]:
		conditions.append(f"{column} IN ({', '.join(['%s'] * len(values))})")
		bindings.extend(values)
	with connection.cursor() as cursor:
		cursor.execute(f'''SELECT TOP 30001 batch.machine, batch.product_name, config.id, config.item_no,
			config.item_name, config.unit, record.collect_time, record.actual_value
			FROM inspection_record AS record JOIN batch_info AS batch ON batch.id = record.batch_id
			JOIN parameter_config AS config ON config.id = record.parameter_id
			WHERE {' AND '.join(conditions)} ORDER BY record.collect_time, record.id''', bindings)
		rows = cursor.fetchall()
	if len(rows) > 30000:
		raise ValueError('数据超过 30000 个点，请缩短时间范围或减少选项。')
	series = {}
	for machine, product, parameter_id, item_no, name, unit, collected, value in rows:
		line = series.setdefault((machine, product, parameter_id), {'machine': machine, 'product': product,
			'parameter': name, 'item_no': item_no, 'unit': unit or '', 'points': []})
		line['points'].append([collected.isoformat(timespec='milliseconds') + '+08:00', value])
	return {'series': list(series.values())}


def read_inspection_details(record_id):
	with connection.cursor() as cursor:
		cursor.execute('''
			SELECT CAST(record.id AS VARCHAR(20)) AS id, batch.batch_no, batch.product_name,
				config.item_no, config.item_name, config.plc_address, record.actual_value,
				config.unit, config.control_type, record.result
			FROM inspection_record AS anchor
			JOIN inspection_record AS record ON record.batch_id = anchor.batch_id
				AND record.collect_time = anchor.collect_time
				AND COALESCE(TRIM(record.result), '') = COALESCE(TRIM(anchor.result), '')
			JOIN batch_info AS batch ON batch.id = record.batch_id
			JOIN parameter_config AS config ON config.id = record.parameter_id
			WHERE anchor.id = %s ORDER BY config.id, record.id
		''', [record_id])
		columns = [column[0] for column in cursor.description]
		return [dict(zip(columns, row)) for row in cursor.fetchall()]


def read_overview_points():
	points = []
	groups = defaultdict(list)
	for record in ParameterConfig.objects.order_by('id'):
		point = {
			'id': str(record.pk), 'machine': record.machine, 'parameter_id': record.pk,
			'item_no': record.item_no, 'item_name': record.item_name, 'address': record.plc_address,
			'data_type': record.data_type, 'scale_factor': record.scale_factor, 'unit': record.unit,
			'config_status': 'UNSUPPORTED', 'read_status': 'UNSUPPORTED', 'value': None,
		}
		points.append(point)
		address = WORD_ADDRESS.fullmatch(record.plc_address.strip().upper())
		data_type = record.data_type.strip().upper()
		if not address:
			continue
		start_word = int(address[1])
		canonical_address = f'D{start_word}'
		is_ascii = data_type == 'ASCII' and canonical_address in ASCII_BYTE_COUNTS
		if start_word > 65535 or (data_type not in WORD_TYPES and not is_ascii):
			continue
		point['config_status'] = 'CONFIGURED'
		device = PLC_DEVICES.get(record.machine)
		if device is None:
			point['read_status'] = 'NOT_CONFIGURED'
			continue
		point['read_status'] = 'UNAVAILABLE'
		groups[device].append((point, (canonical_address, data_type)))

	for device, entries in groups.items():
		readings = {}
		try:
			with FinsWordReader(device[0], destination_node=device[1], timeout=3) as reader:
				for address, data_type in dict.fromkeys(key for _, key in entries):
					key = (address, data_type)
					try:
						if data_type == 'ASCII':
							value = reader.read_ascii(address, ASCII_BYTE_COUNTS[address])
						else:
							value = reader.read(address, data_type)
						readings[key] = ('READ_OK', value)
					except ValueError:
						readings[key] = ('READ_ERROR', None)
		except (OSError, ValueError):
			pass
		for point, key in entries:
			status, raw_value = readings.get(key, ('UNAVAILABLE', None))
			point['read_status'] = status
			if key[1] == 'ASCII':
				point['value'] = raw_value or None
			elif raw_value is not None:
				point['value'] = raw_value * point['scale_factor']

	return {'points': points, 'read_at': timezone.now().isoformat()}