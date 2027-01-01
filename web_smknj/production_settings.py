import os

from .settings import *  # noqa: F401,F403

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("DJANGO_SECRET_KEY wajib diisi untuk production")
if len(SECRET_KEY) < 50:
    raise RuntimeError("DJANGO_SECRET_KEY minimal 50 karakter untuk production")

DEBUG = False
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("DJANGO_DB_NAME") or "smknj",
        "USER": os.environ.get("DJANGO_DB_USER") or "areybra",
        "PASSWORD": os.environ.get("DJANGO_DB_PASSWORD"),
        "HOST": os.environ.get("DJANGO_DB_HOST") or "127.0.0.1",
        "PORT": os.environ.get("DJANGO_DB_PORT") or "3306",
        "CONN_MAX_AGE": int(os.environ.get("DJANGO_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            "charset": "utf8mb4",
            # Shared hosting dapat memutus koneksi MySQL yang idle, misalnya saat
            # createsuperuser menunggu input password. Perpanjang batas idle sesi.
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES', wait_timeout=600",
        },
    }
}

if not DATABASES["default"]["PASSWORD"]:
    raise RuntimeError("DJANGO_DB_PASSWORD wajib diisi melalui env untuk production")

_SECURITY_MIDDLEWARE = "django.middleware.security.SecurityMiddleware"
_GZIP_MIDDLEWARE = "otak_aplikasi.middleware.GZipSkipMediaMiddleware"
_WHITENOISE_MIDDLEWARE = "whitenoise.middleware.WhiteNoiseMiddleware"

# Rebuild the order instead of blind insert(1): GZip must wrap WhiteNoise so
# static text assets are compressed, while WhiteNoise stays right after
# Security/GZip. Response flow is WhiteNoise -> GZip -> client.
MIDDLEWARE = [m for m in MIDDLEWARE if m != _WHITENOISE_MIDDLEWARE]
if _SECURITY_MIDDLEWARE not in MIDDLEWARE:
    MIDDLEWARE.insert(0, _SECURITY_MIDDLEWARE)
if _GZIP_MIDDLEWARE not in MIDDLEWARE:
    MIDDLEWARE.insert(MIDDLEWARE.index(_SECURITY_MIDDLEWARE) + 1, _GZIP_MIDDLEWARE)
MIDDLEWARE.insert(MIDDLEWARE.index(_GZIP_MIDDLEWARE) + 1, _WHITENOISE_MIDDLEWARE)
# Shared hosting often limits thread/process counts (CloudLinux LVE). WhiteNoise's
# compressed storage uses a ThreadPoolExecutor during collectstatic and can fail with
# "can't start new thread". Serve plain collected files by default; opt in explicitly
# if the host allows it.
_staticfiles_backend = os.environ.get(
    "DJANGO_STATICFILES_BACKEND",
    "django.contrib.staticfiles.storage.StaticFilesStorage",
)
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": _staticfiles_backend},
}
# Nama file statis belum ber-hash (StaticFilesStorage), jadi jangan pakai
# nilai immutable setahun. Tujuh hari cukup untuk CSS/JS/gambar yang jarang
# berubah; pastikan default tetap StaticFilesStorage, bukan manifest.
WHITENOISE_MAX_AGE = int(os.environ.get("WHITENOISE_MAX_AGE", "604800"))

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# HTTPS is the production default. Staging over plain HTTP must opt out with DJANGO_HTTPS=0.
_HTTPS_ENABLED = os.environ.get("DJANGO_HTTPS", "1") != "0"
SECURE_SSL_REDIRECT = _HTTPS_ENABLED
SESSION_COOKIE_SECURE = _HTTPS_ENABLED
CSRF_COOKIE_SECURE = _HTTPS_ENABLED
SECURE_HSTS_SECONDS = 31536000 if _HTTPS_ENABLED else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = _HTTPS_ENABLED
SECURE_HSTS_PRELOAD = _HTTPS_ENABLED

# Opt-in for TLS terminated by a reverse proxy that overwrites X-Forwarded-Proto.
# Off by default: with Waitress exposed directly a client could spoof the header.
if os.environ.get("DJANGO_BEHIND_TLS_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
