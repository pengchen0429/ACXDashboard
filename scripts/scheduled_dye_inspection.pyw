import logging
import os
import sys
from io import StringIO
from logging.handlers import RotatingFileHandler
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    log_dir = Path(os.environ['LOCALAPPDATA']) / 'ACXDashboard' / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(log_dir / 'dye-inspection.log', maxBytes=1024 * 1024,
                                  backupCount=3, encoding='utf-8')
    logging.basicConfig(level=logging.INFO, handlers=[handler], format='%(asctime)s %(message)s')
    logger = logging.getLogger('dyecontrol.scheduler')
    try:
        os.chdir(root)
        sys.path.insert(0, str(root))
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
        from django.core.management import call_command
        import django

        logger.info('Collection started')
        django.setup()
        output = StringIO()
        call_command('collect_dye_inspections', stdout=output, stderr=output, no_color=True)
        logger.info('Collection finished: %s', output.getvalue().strip())
    except Exception:
        logger.exception('Collection failed')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())