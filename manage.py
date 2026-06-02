#!/usr/bin/env python
import os
import sys


def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'CheckMateAI.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc

    from dotenv import load_dotenv
    load_dotenv()
    port = os.environ.get('DJANGO_PORT', '8000')
    if len(sys.argv) == 1 or sys.argv[1] == 'runserver':
        sys.argv = [sys.argv[0], 'runserver', f'127.0.0.1:{port}']

    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
