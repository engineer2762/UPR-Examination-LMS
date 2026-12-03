"""Copy the existing SQLite project data into the configured PostgreSQL database.

Run after configuring .env and applying PostgreSQL migrations:
    python manage.py transfer_sqlite_to_postgres
"""
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import BaseCommand, CommandError, call_command
from django.db import connections, transaction


class Command(BaseCommand):
    help = 'Safely copy project data from db.sqlite3 into the configured PostgreSQL database.'

    def add_arguments(self, parser):
        parser.add_argument('--sqlite-path', default=str(settings.BASE_DIR / 'db.sqlite3'))
        parser.add_argument('--backup-path', default='')

    def handle(self, *args, **options):
        target = connections['default']
        if target.vendor != 'postgresql':
            raise CommandError('The configured default database must be PostgreSQL.')

        source_path = Path(options['sqlite_path']).resolve()
        if not source_path.is_file():
            raise CommandError(f'SQLite source database not found: {source_path}')

        from django.contrib.auth import get_user_model
        from apps.academics.models import College, StudentProfile
        if (get_user_model().objects.using('default').exists()
                or College.objects.using('default').exists()
                or StudentProfile.objects.using('default').exists()):
            raise CommandError('PostgreSQL already contains project data; refusing to merge and risk duplicates.')

        backup_path = Path(options['backup_path']).resolve() if options['backup_path'] else source_path.with_name(
            f'{source_path.stem}.before_postgres{source_path.suffix}')
        if backup_path.exists():
            raise CommandError(f'Backup already exists; choose another --backup-path: {backup_path}')
        import shutil
        shutil.copy2(source_path, backup_path)

        source_config = connections.databases['default'].copy()
        source_config.update({
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': str(source_path),
            'USER': '',
            'PASSWORD': '',
            'HOST': '',
            'PORT': '',
            'TIME_ZONE': None,
            'CONN_MAX_AGE': 0,
            'OPTIONS': {'timeout': 30},
        })
        connections.databases['sqlite_source'] = source_config
        try:
            # Upgrade only the source schema before export so newly added nullable
            # workflow fields are represented safely in the fixture.
            call_command('migrate', database='sqlite_source', interactive=False, verbosity=0)
            with tempfile.TemporaryDirectory(prefix='upr-sqlite-export-') as temp_dir:
                fixture = Path(temp_dir) / 'upr-data.json'
                call_command(
                    'dumpdata', database='sqlite_source', output=str(fixture),
                    natural_foreign=True,
                    exclude=['contenttypes', 'auth.permission', 'sessions'], verbosity=0,
                )
                with transaction.atomic(using='default'):
                    call_command('loaddata', str(fixture), database='default', verbosity=0)
        except Exception as exc:
            raise CommandError(f'Data transfer failed. SQLite backup retained at {backup_path}. {exc}') from exc
        finally:
            connections['sqlite_source'].close()
            connections.databases.pop('sqlite_source', None)

        self.stdout.write(self.style.SUCCESS(
            f'SQLite data copied to PostgreSQL. Source backup retained at {backup_path}.'
        ))
