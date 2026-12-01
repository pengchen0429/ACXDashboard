from django.core.management.base import BaseCommand

from apps.dyecontrol.services import collect_inspection_records


class Command(BaseCommand):
	help = 'Read dye PLC parameters once and save numeric inspection records.'

	def handle(self, *args, **options):
		counts = collect_inspection_records()
		self.stdout.write(', '.join(f'{machine}: {count} inserted' for machine, count in counts.items()))