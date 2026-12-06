"""Start a loopback-only Django server with a throwaway database for Playwright."""

import os
from pathlib import Path
from secrets import token_urlsafe
import sys
from tempfile import TemporaryDirectory

from django.core.management import execute_from_command_line


if __name__ == '__main__':
    port = int(sys.argv[1])
    with TemporaryDirectory(prefix='habitflow-e2e-') as temp_dir:
        # Override developer settings before Django reads .env.
        os.environ.update({
            'DJANGO_SETTINGS_MODULE': 'core.settings',
            'DJANGO_DB_PATH': str(Path(temp_dir) / 'db.sqlite3'),
            'DJANGO_SECRET_KEY': token_urlsafe(48),
            'DJANGO_DEBUG': 'true',
            'DJANGO_ALLOWED_HOSTS': '127.0.0.1',
        })
        execute_from_command_line(['manage.py', 'migrate', '--noinput'])
        execute_from_command_line(['manage.py', 'runserver', f'127.0.0.1:{port}', '--noreload'])
