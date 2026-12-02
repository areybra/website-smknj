# TASK-008: HTTPS default + urutan middleware produksi (Medium)

## Brief
Dua temuan Medium audit final:
1. `production_settings.py:42-48` — HTTPS enforcing hanya aktif bila `DJANGO_HTTPS=1`. Default produksi harus aman tanpa perlu opt-in.
2. `production_settings.py:35` — `MIDDLEWARE.insert(1, WhiteNoiseMiddleware)` tidak menjamin posisi setelah `SecurityMiddleware` secara eksplisit.

## Depends
TASK-003, TASK-002

## Files
- web_smknj/production_settings.py

## Interfaces
- HTTPS aktif secara default di `production_settings.py`: `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS=31536000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS=True`, `SECURE_HSTS_PRELOAD=True`.
- Ada satu opt-out eksplisit untuk staging HTTP lokal: `DJANGO_HTTPS=0` → semua setelan HTTPS dimatikan (HSTS=0, redirect False, cookie secure False). Nilai lain/absent → HTTPS aktif.
- `WhiteNoiseMiddleware` dijamin tepat setelah `django.middleware.security.SecurityMiddleware` (bukan sekadar index 1), idempoten (tidak dobel bila sudah ada).
- Tidak mengubah `web_smknj/settings.py`.

## Test
- `python manage.py check` → exit 0.
- Import `production_settings` dengan env wajib (`DJANGO_SECRET_KEY`, `DJANGO_DB_PASSWORD`) lalu assert:
  - default: `SECURE_SSL_REDIRECT is True`, `SESSION_COOKIE_SECURE is True`, `CSRF_COOKIE_SECURE is True`, `SECURE_HSTS_SECONDS == 31536000`.
  - `DJANGO_HTTPS=0`: redirect/cookie/HSTS mati.
  - `MIDDLEWARE.index(WhiteNoise) == MIDDLEWARE.index(Security) + 1` pada kedua kasus.
- Tanpa env wajib: `RuntimeError` tetap terjadi (tidak regresi TASK-003).

## Evidence

### RED

Sebelum perubahan, skrip `C:\Users\445\AppData\Local\Temp\opencode\task008_check.py` (import `web_smknj.production_settings` di subprocess dengan `DJANGO_SECRET_KEY`/`DJANGO_DB_PASSWORD` dummy):

```
D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task008_check.py
== case: default (DJANGO_HTTPS absent) ==
[FAIL] SECURE_SSL_REDIRECT is True
[FAIL] SESSION_COOKIE_SECURE is True
[FAIL] CSRF_COOKIE_SECURE is True
[FAIL] SECURE_HSTS_SECONDS == 31536000
[FAIL] SECURE_HSTS_INCLUDE_SUBDOMAINS is True
[FAIL] SECURE_HSTS_PRELOAD is True
[PASS] WhiteNoise present exactly once
[PASS] WhiteNoise directly after SecurityMiddleware

== case: DJANGO_HTTPS=0 ==
[FAIL] SECURE_SSL_REDIRECT is False
[FAIL] SESSION_COOKIE_SECURE is False
[FAIL] CSRF_COOKIE_SECURE is False
[FAIL] SECURE_HSTS_SECONDS == 0
[FAIL] SECURE_HSTS_INCLUDE_SUBDOMAINS is False
[FAIL] SECURE_HSTS_PRELOAD is False
[PASS] WhiteNoise present exactly once
[PASS] WhiteNoise directly after SecurityMiddleware

== case: missing required env -> RuntimeError ==
[PASS] RuntimeError raised without required env (exit=1)

RESULT: FAIL (12 failing check(s))
EXIT=1
```

Default produksi tidak aman (atribut HTTPS tidak ada tanpa `DJANGO_HTTPS=1`).

### GREEN

```
D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task008_check.py
== case: default (DJANGO_HTTPS absent) ==
[PASS] SECURE_SSL_REDIRECT is True
[PASS] SESSION_COOKIE_SECURE is True
[PASS] CSRF_COOKIE_SECURE is True
[PASS] SECURE_HSTS_SECONDS == 31536000
[PASS] SECURE_HSTS_INCLUDE_SUBDOMAINS is True
[PASS] SECURE_HSTS_PRELOAD is True
[PASS] WhiteNoise present exactly once
[PASS] WhiteNoise directly after SecurityMiddleware

== case: DJANGO_HTTPS=0 ==
[PASS] SECURE_SSL_REDIRECT is False
[PASS] SESSION_COOKIE_SECURE is False
[PASS] CSRF_COOKIE_SECURE is False
[PASS] SECURE_HSTS_SECONDS == 0
[PASS] SECURE_HSTS_INCLUDE_SUBDOMAINS is False
[PASS] SECURE_HSTS_PRELOAD is False
[PASS] WhiteNoise present exactly once
[PASS] WhiteNoise directly after SecurityMiddleware

== case: missing required env -> RuntimeError ==
[PASS] RuntimeError raised without required env (exit=1)

RESULT: PASS (0 failing check(s))
EXIT=0
```

Idempotensi: modul di-`importlib.reload()` sebelum assert; WhiteNoise tetap muncul tepat sekali.

```
D:\website-smknj\env\Scripts\python.exe manage.py check
System check identified 1 issue (0 silenced).  # ckeditor.W001, sudah ada sebelumnya
EXIT=0
```

## Catatan risiko
HSTS preload adalah komitmen jangka panjang untuk domain yang didaftarkan. Setelan header aman; pendaftaran ke daftar preload browser tetap keputusan operasional Bos. Untuk staging tanpa TLS, set `DJANGO_HTTPS=0`.

## Review
(isi oleh @reviewer)

## Status
[NEXT: @reviewer]
