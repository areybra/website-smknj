"""WSGI entry point untuk cPanel Python App (Passenger) dan server WSGI lain."""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "web_smknj.production_settings")

from web_smknj.wsgi import application  # noqa: E402,F401
