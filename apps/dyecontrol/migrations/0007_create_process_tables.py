from django.db import migrations


STATEMENTS = (
	'''
	CREATE TABLE dbo.parameter_config (
		id BIGINT IDENTITY(1,1) PRIMARY KEY,
		machine VARCHAR(20) NOT NULL,
		item_no VARCHAR(20) NOT NULL,
		item_name NVARCHAR(100) NOT NULL,
		plc_address VARCHAR(50) NOT NULL,
		data_type VARCHAR(20) NOT NULL,
		scale_factor DECIMAL(10,4) NOT NULL DEFAULT 1,
		tolerance_min DECIMAL(18,4) NULL,
		tolerance_max DECIMAL(18,4) NULL,
		control_type VARCHAR(10) NULL,
		unit VARCHAR(20) NULL,
		create_time DATETIME NOT NULL DEFAULT GETDATE()
	)
	''',
	'CREATE UNIQUE INDEX UK_parameter_machine_itemno ON dbo.parameter_config(machine, item_no)',
	'CREATE UNIQUE INDEX UK_parameter_machine_plcaddr ON dbo.parameter_config(machine, plc_address)',
	'''
	CREATE TABLE dbo.batch_info (
		id BIGINT IDENTITY(1,1) PRIMARY KEY,
		machine VARCHAR(20) NOT NULL,
		batch_no VARCHAR(100) NOT NULL,
		product_name VARCHAR(100) NULL,
		start_time DATETIME NULL,
		end_time DATETIME NULL,
		status VARCHAR(20) NOT NULL DEFAULT 'RUNNING',
		create_time DATETIME NOT NULL DEFAULT GETDATE()
	)
	''',
	'CREATE INDEX IX_batch_batchno ON dbo.batch_info(batch_no)',
	'CREATE INDEX IX_batch_machine ON dbo.batch_info(machine)',
	'''
	CREATE TABLE dbo.inspection_record (
		id BIGINT IDENTITY(1,1) PRIMARY KEY,
		batch_id BIGINT NOT NULL,
		parameter_id BIGINT NOT NULL,
		actual_value DECIMAL(18,4) NULL,
		result VARCHAR(10) NULL,
		collect_time DATETIME NOT NULL DEFAULT GETDATE(),
		CONSTRAINT FK_record_batch FOREIGN KEY (batch_id) REFERENCES dbo.batch_info(id),
		CONSTRAINT FK_record_parameter FOREIGN KEY (parameter_id) REFERENCES dbo.parameter_config(id)
	)
	''',
	'CREATE INDEX IX_record_batch ON dbo.inspection_record(batch_id)',
	'CREATE INDEX IX_record_parameter ON dbo.inspection_record(parameter_id)',
	'CREATE INDEX IX_record_collecttime ON dbo.inspection_record(collect_time)',
	'CREATE INDEX IX_record_batch_parameter ON dbo.inspection_record(batch_id, parameter_id)',
	'''
	CREATE TABLE dbo.process_parameter (
		id BIGINT IDENTITY(1,1) PRIMARY KEY,
		product_code VARCHAR(50) NOT NULL,
		product_name VARCHAR(100) NOT NULL,
		machine VARCHAR(20) NOT NULL,
		item_no VARCHAR(20) NOT NULL,
		item_name NVARCHAR(100) NOT NULL,
		setup_value DECIMAL(18,4) NULL,
		tolerance_min DECIMAL(18,4) NULL,
		tolerance_max DECIMAL(18,4) NULL,
		control_type VARCHAR(10) NULL,
		create_time DATETIME NULL DEFAULT GETDATE()
	)
	''',
)


def create_process_tables(apps, schema_editor):
	if schema_editor.connection.vendor == 'microsoft':
		for statement in STATEMENTS:
			schema_editor.execute(statement)


class Migration(migrations.Migration):
	dependencies = [('dyecontrol', '0006_cnxdyemachine_control_type')]
	operations = [migrations.RunPython(create_process_tables)]