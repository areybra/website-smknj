#!/usr/bin/env python3
"""Django's command-line utility for administrative tasks."""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEPLOY_ENV = BASE_DIR / "deploy.env"


def load_env_file(path):
    """Muat KEY=value dari deploy.env tanpa parsing shell."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            os.environ[key] = value


def main():
    """Run administrative tasks."""
    load_env_file(DEPLOY_ENV)
    if DEPLOY_ENV.is_file():
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "web_smknj.production_settings")
    else:
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "web_smknj.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
