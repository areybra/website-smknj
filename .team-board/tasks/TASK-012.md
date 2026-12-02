# TASK-012: Blocker produksi — deploy.bat mematikan HTTPS + proxy TLS (High)

## Brief
Dua temuan High specialist security-privacy:
1. `deploy.bat:14` memaksa `DJANGO_HTTPS=0`, mematikan redirect, cookie Secure, dan HSTS pada jalur deploy yang didokumentasikan README.
2. `production_settings.py` tidak menyetel `SECURE_PROXY_SSL_HEADER`; Waitress listen `0.0.0.0:8000` sehingga TLS harus di reverse proxy. Tanpa header, `request.is_secure()` False → redirect loop dan HSTS tidak pernah dikirim.

## Depends
TASK-008

## Files
- deploy.bat
- web_smknj/production_settings.py
- README.md (bagian deploy, jika menyebut `DJANGO_HTTPS=0`/localhost)

## Interfaces
- `deploy.bat`: hapus `set DJANGO_HTTPS=0`. Jangan hardcode `DJANGO_ALLOWED_HOSTS`/`DJANGO_CSRF_TRUSTED_ORIGINS` ke localhost; biarkan nilai dari `deploy.env` (sudah di-load baris 7) atau default settings. Nilai DB tetap boleh hardcode seperti sekarang.
- `production_settings.py`: tambah opt-in eksplisit `DJANGO_BEHIND_TLS_PROXY=1` → `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`. Default tidak diset (mencegah spoof header saat Waitress diakses langsung).
- Dokumentasikan di README: produksi di belakang proxy TLS wajib set `DJANGO_BEHIND_TLS_PROXY=1` + proxy menimpa `X-Forwarded-Proto`; tanpa proxy set `DJANGO_HTTPS=0` hanya untuk staging HTTP lokal.
- Jangan mengubah `settings.py`.

## Test
- `manage.py check` → exit 0.
- Subprocess import `production_settings` dengan env wajib:
  - tanpa `DJANGO_BEHIND_TLS_PROXY` → `SECURE_PROXY_SSL_HEADER` absent/None.
  - `=1` → `('HTTP_X_FORWARDED_PROTO','https')`.
  - `DJANGO_HTTPS=0` tetap mematikan redirect/HSTS/cookie.
- `findstr /i "DJANGO_HTTPS=0" deploy.bat` → 0 match.
- `findstr /i "DJANGO_ALLOWED_HOSTS" deploy.bat` → 0 match (tidak override localhost).
- `check --deploy` dengan `DJANGO_BEHIND_TLS_PROXY=1` tidak menambah warning baru.

## Evidence

### RED
`D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task012_check.py` → exit 1 → 5 FAIL:
`flag proxy header: None` (harus `('HTTP_X_FORWARDED_PROTO','https')`), `https=0 + flag header: None`,
`deploy.bat DJANGO_HTTPS=0 lines: 1`, `deploy.bat DJANGO_ALLOWED_HOSTS lines: 1`,
`deploy.bat DJANGO_CSRF_TRUSTED_ORIGINS lines: 1`.

`findstr /i /c:"DJANGO_HTTPS=0" deploy.bat` → exit 0 → `set DJANGO_HTTPS=0`
`findstr /i /c:"DJANGO_ALLOWED_HOSTS" deploy.bat` → exit 0 → `set DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1`

### GREEN
`D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task012_check.py` → exit 0 → 14 PASS, `RESULT: PASS`:
- tanpa flag → `SECURE_PROXY_SSL_HEADER` None, HTTPS aktif (`redirect True`)
- `DJANGO_BEHIND_TLS_PROXY=1` → `['HTTP_X_FORWARDED_PROTO','https']`
- `DJANGO_HTTPS=0` → redirect False, HSTS 0, cookie secure False, header None
- `DJANGO_HTTPS=0` + flag → header diset, HTTPS security tetap off
- `deploy.bat` 0 baris `DJANGO_HTTPS=0` / `DJANGO_ALLOWED_HOSTS` / `DJANGO_CSRF_TRUSTED_ORIGINS`
- `manage.py check` → exit 0 → `System check identified no issues (0 silenced).`

`findstr /i /c:"DJANGO_HTTPS=0" deploy.bat` → exit 1 (0 match)
`findstr /i /c:"DJANGO_ALLOWED_HOSTS" deploy.bat` → exit 1 (0 match)

`manage.py check --deploy` tanpa flag dan dengan `DJANGO_BEHIND_TLS_PROXY=1` → keduanya exit 0, warning
identik (hanya `security.W009` dari SECRET_KEY uji pendek). Tidak ada warning baru.

deploy.bat tidak dieksekusi; waitress tidak dijalankan.

Commit: `fix(deploy): HTTPS aktif default + dukungan reverse proxy TLS`

## Catatan risiko
`SECURE_PROXY_SSL_HEADER` hanya aman bila proxy menimpa header klien. Jangan aktifkan saat Waitress terekspos langsung. HSTS preload tetap keputusan operasional domain.

## Review
(isi oleh @reviewer)

## Status
[NEXT: @reviewer]
