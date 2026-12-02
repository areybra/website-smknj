# TASK-009: Tutup temuan Low yang aman dan terisolasi

## Brief
Tiga temuan Low audit final yang perbaikannya kecil, terisolasi, dan tidak mengubah perilaku publik:
1. `otak_aplikasi/views.py` — `email_msg.send()` di dalam `except Exception` tanpa logging; kegagalan SMTP tidak terekam.
2. `otak_aplikasi/admin.py` — inline `FilePengumuman` tidak memakai filter akses yang sama dengan `pengumumanAdmin.get_queryset` (non-superuser hanya boleh melihat pengumuman `penting=True`).
3. `web_smknj/settings.py:147` — `SESSION_ENGINE=cached_db` berbagi sesi lewat cache; pakai backend DB biasa.

Di luar scope (deferral eksplisit):
- `index.html:84` `striptags` — file sedang kotor oleh perubahan sesi lain; jangan disentuh di task ini.
- Otorisasi `download_pengumuman_file` / enumerasi `file_id` — lampiran pengumuman memang publik; perubahan otorisasi butuh keputusan produk.

## Depends
TASK-002, TASK-005

## Files
- otak_aplikasi/views.py
- otak_aplikasi/admin.py
- web_smknj/settings.py

## Interfaces
- `views.py`: tambah `logger = logging.getLogger(__name__)`; pada blok `except` kirim email kontak, panggil `logger.exception(...)` dengan konteks non-sensitif (tanpa isi pesan/form). Pesan ke pengguna tetap generik. Jangan ubah `fail_silently=False` menjadi `True`.
- `admin.py`: `FilePengumumanInline.get_queryset(request)` → non-superuser difilter `pengumuman__penting=True`.
- `settings.py`: `SESSION_ENGINE = 'django.contrib.sessions.backends.db'`.
- Tidak mengubah template, tidak menambah dependency.

## Test
- `python manage.py check` → exit 0.
- `manage.py shell` / skrip: inline queryset dengan user non-superuser stub → hanya file dari pengumuman `penting=True`; superuser → semua.
- Render form admin `Pengumuman` (atau instansiasi inline) tidak error.
- Konfirmasi `SESSION_ENGINE` terbaca backend DB.
- Uji jalur error email: mock `EmailMessage.send` raise → respons tetap 200 + pesan error generik + `logger.exception` terpanggil (capture via `assertLogs`), tidak ada traceback ke pengguna.

## Evidence

### RED
Skrip: `C:\Users\445\AppData\Local\Temp\opencode\task009_check.py` (stub/mock, tanpa MySQL).

```
D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task009_check.py
FAIL SESSION_ENGINE=db: AssertionError: SESSION_ENGINE='django.contrib.sessions.backends.cached_db'
FAIL inline non-superuser filter penting: AssertionError: queryset non-superuser tidak difilter penting: SELECT ... FROM `otak_aplikasi_filepengumuman`
PASS inline superuser tanpa filter
FAIL email gagal -> 200 + logger.exception + pesan generik: AssertionError: Expected 'exception' to have been called once. Called 0 times.
FAIL log email tanpa data sensitif: AttributeError: module 'otak_aplikasi.views' has no attribute 'logger'

RESULT: RED (4 gagal)
EXIT=1
```

### GREEN
```
D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task009_check.py
PASS SESSION_ENGINE=db
PASS inline non-superuser filter penting
PASS inline superuser tanpa filter
PASS email gagal -> 200 + logger.exception + pesan generik
PASS log email tanpa data sensitif

RESULT: GREEN (semua lolos)
EXIT=0
```

```
D:\website-smknj\env\Scripts\python.exe manage.py check
System check identified 1 issue (0 silenced).   # WARN ckeditor.W001, sudah ada sebelumnya
EXIT=0
```

Perubahan: `views.py` (`import logging`, `logger = logging.getLogger(__name__)`, `logger.exception('Gagal mengirim email formulir kontak')` di blok `except`, tanpa data pribadi); `admin.py` (`FilePengumumanInline.get_queryset` filter `pengumuman__penting=True` untuk non-superuser); `settings.py` (`SESSION_ENGINE = db`).

## Catatan risiko
`cached_db` → `db` menambah query sesi per request; dapat diterima untuk situs sekolah. Log email tidak boleh memuat alamat/pesan pengirim (data pribadi).

## Review
(isi oleh @reviewer)

## Status
[NEXT: @reviewer]
