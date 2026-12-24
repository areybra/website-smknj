"""WSGI entry point untuk cPanel Python App (Passenger) dan server WSGI lain."""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_env_file(path):
    """Muat KEY=value dari deploy.env tanpa parsing shell (aman untuk karakter khusus)."""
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
            # deploy.env adalah konfigurasi aplikasi ini; menimpa nilai lama yang mungkin
            # tersisa di environment proses Passenger.
            os.environ[key] = value


if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

load_env_file(BASE_DIR / "deploy.env")
# Jangan pakai setdefault: env cPanel bisa menyimpan DJANGO_SETTINGS_MODULE lama
# (mis. web_smknj.settings) yang membuat ALLOWED_HOSTS kembali ke localhost.
os.environ["DJANGO_SETTINGS_MODULE"] = "web_smknj.production_settings"

from web_smknj.wsgi import application  # noqa: E402,F401
