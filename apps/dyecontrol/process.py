from django import forms
from django.db import connection, transaction


class RequirementForm(forms.Form):
	product_code = forms.CharField(max_length=50)
	product_name = forms.CharField(max_length=100)
	parameter_id = forms.IntegerField(min_value=1, max_value=9223372036854775807)
	setup_value = forms.DecimalField(required=False, max_digits=18, decimal_places=4)
	tolerance_min = forms.DecimalField(required=False, max_digits=18, decimal_places=4)
	tolerance_max = forms.DecimalField(required=False, max_digits=18, decimal_places=4)

	def clean(self):
		data = super().clean()
		low, high = data.get('tolerance_min'), data.get('tolerance_max')
		if not self.errors and all(value is None for value in (low, high, data.get('setup_value'))):
			raise forms.ValidationError('请至少填写一项工艺数值。')
		if low is not None and high is not None and low > high:
			raise forms.ValidationError('公差下限不能大于公差上限。')
		return data


def read_process_data(product=None):
	with connection.cursor() as cursor:
		if product is None:
			cursor.execute('''SELECT product_name FROM batch_info WHERE product_name IS NOT NULL
				UNION SELECT product_name FROM process_parameter ORDER BY product_name''')
			products = [row[0] for row in cursor.fetchall() if row[0]]
			cursor.execute('''SELECT CAST(id AS VARCHAR(20)) AS id, machine, item_no, item_name, unit, control_type
				FROM parameter_config WHERE UPPER(data_type) <> 'ASCII' ORDER BY machine, item_no''')
		else:
			cursor.execute('''SELECT CAST(id AS VARCHAR(20)) AS id, product_code, machine, item_no, item_name,
				setup_value, tolerance_min, tolerance_max, control_type FROM process_parameter
				WHERE product_name = %s ORDER BY product_code, machine, item_no, id''', [product])
		columns = [column[0] for column in cursor.description]
		rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
	return {'products': products, 'parameters': rows} if product is None else {'records': rows}


def save_requirement(data):
	with transaction.atomic(), connection.cursor() as cursor:
		cursor.execute("SELECT machine, item_no, item_name, control_type FROM parameter_config WHERE id=%s AND UPPER(data_type) <> 'ASCII'", [data['parameter_id']])
		parameter = cursor.fetchone()
		if parameter is None:
			raise ValueError('所选参数不存在，请刷新后重试。')
		machine, item_no, item_name, control = parameter
		lock = ' WITH (UPDLOCK, HOLDLOCK)' if connection.vendor == 'microsoft' else ''
		cursor.execute(f'SELECT id, product_name FROM process_parameter{lock} WHERE product_code=%s AND machine=%s AND item_no=%s', [data['product_code'], machine, item_no])
		matches = cursor.fetchall()
		if len(matches) > 1 or (matches and matches[0][1] != data['product_name']):
			raise ValueError('该产品编码和参数已有冲突记录，请核对产品信息。')
		values = [str(data[key]) if data[key] is not None else None for key in ('setup_value', 'tolerance_min', 'tolerance_max')]
		if matches:
			cursor.execute('UPDATE process_parameter SET item_name=%s, control_type=%s, setup_value=%s, tolerance_min=%s, tolerance_max=%s WHERE id=%s', [item_name, control, *values, matches[0][0]])
		else:
			cursor.execute('''INSERT INTO process_parameter (product_code, product_name, machine, item_no, item_name, control_type, setup_value, tolerance_min, tolerance_max)
				VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)''', [data['product_code'], data['product_name'], machine, item_no, item_name, control, *values])