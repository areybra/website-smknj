# TASK-010: Migrasi CKEditor 4.22.1 (EOL) → django-ckeditor-5 (Medium)

## Brief
`django-ckeditor==6.7.1` membundel CKEditor 4.22.1 yang EOL dan punya CVE tak tertambal (`ckeditor.W001`). Ganti runtime editor ke `django-ckeditor-5==0.2.20` (CKEditor 5). Paket lama tetap dipasang hanya karena `migrations/0001_initial.py` mengimpor `ckeditor.fields.RichTextField`; jangan edit migrasi historis.

## Depends
TASK-002, TASK-007

## Files
- requirements.txt
- web_smknj/settings.py
- web_smknj/urls.py
- web_smknj/storage.py (baru)
- otak_aplikasi/models.py
- otak_aplikasi/migrations/0002_*.py (baru, hasil makemigrations)

## Interfaces
- `pip install django-ckeditor-5==0.2.20` di venv proyek (`D:\website-smknj\env`), tambahkan pin ke `requirements.txt`. Pertahankan `django-ckeditor==6.7.1` dengan komentar `# migration history only: 0001_initial imports ckeditor.fields`.
- `INSTALLED_APPS`: hapus `'ckeditor'` dan `'ckeditor_uploader'`, tambah `'django_ckeditor_5'`.
- `settings.py`: hapus `CKEDITOR_UPLOAD_PATH` + `CKEDITOR_CONFIGS`; tambah:
  - `CKEDITOR_5_FILE_STORAGE = 'web_smknj.storage.CKEditor5Storage'` (lokasi `MEDIA_ROOT/uploads`, sama dengan path upload lama).
  - `CKEDITOR_5_CONFIGS = {'default': {'toolbar': [...], 'height': 300, 'width': '100%'}}` — toolbar minimal: heading, bold, italic, link, bulletedList, numberedList, blockQuote, imageUpload, mediaEmbed, undo, redo.
  - `CKEDITOR_5_FILE_UPLOAD_PERMISSION = 'staff'`, `CKEDITOR_5_ALLOW_ALL_FILE_TYPES = False`.
- `web_smknj/storage.py`: subclass `FileSystemStorage`, `location = MEDIA_ROOT/uploads`.
- `web_smknj/urls.py`: ganti `path('ckeditor/', include('ckeditor_uploader.urls'))` → `path('ckeditor5/', include('django_ckeditor_5.urls'))`.
- `models.py`: `from ckeditor.fields import RichTextField` → `from django_ckeditor_5.fields import CKEditor5Field`; semua pemakaian `RichTextField(...)` → `CKEditor5Field('text', config_name='default', ...)`. Field CKEditor5 mewajibkan argumen posisional tipe (`'text'`) atau `config_name`; gunakan `CKEditor5Field('text', config_name='default', blank=True, null=True)`.
- Jalankan `makemigrations otak_aplikasi` → satu migrasi `AlterField` untuk 3 field (`news.content`, `Jurusan.deskripsi_lengkap`, `ektra.content`). Tidak boleh ada perubahan skema DB nyata (`TextField` → `TextField`).
- Jangan mengubah template publik dan jangan mengembalikan `|safe`.

## Test
- `python manage.py check` → exit 0 dan **tidak ada** warning `ckeditor.W001`.
- `python manage.py makemigrations --check --dry-run` → "No changes detected".
- `python manage.py migrate --plan` → tidak error (migrasi 0002 terdaftar).
- `python manage.py shell`: instansiasi form admin `Pengumuman`/`news` → widget `CKEditor5Widget`, `Media.js` memuat `django_ckeditor_5/dist/bundle.js`.
- `python manage.py collectstatic --noinput --dry-run` (atau `findstatic`) → aset `django_ckeditor_5/dist/bundle.js` ditemukan.
- Grep: 0 match `ckeditor.fields`, `ckeditor_uploader`, `RichTextField` di kode runtime (kecuali migrasi historis).

## Evidence

### RED
Sebelum perubahan (CKEditor 4 masih aktif):

```
[EVIDENCE: RED] env\Scripts\python.exe manage.py check → exit 0 → "System check identified 1 issue": (ckeditor.W001) django-ckeditor bundles CKEditor 4.22.1 which isn't supported anymore ...
[EVIDENCE: RED] python task010_check.py (DJANGO_SETTINGS_MODULE=task010_sqlite_settings) → exit 1 → SUMMARY: 3/8 passed
  [FAIL] system check: ckeditor.W001 present
  [PASS] makemigrations --check: No changes detected in app 'otak_aplikasi'
  [PASS] migrate --plan: OK
  [FAIL] admin forms: Pengumuman.deskripsi=CKEditorWidget bundle=False; news.content=CKEditorWidget bundle=False
  [FAIL] findstatic: No matching file found for 'django_ckeditor_5/dist/bundle.js'.
  [FAIL] grep runtime: settings.py:44 'ckeditor_uploader'; urls.py:48 include('ckeditor_uploader.urls'); models.py:5 from ckeditor.fields import RichTextField; models.py:83 RichTextField(...)
  [PASS] 0001 untouched
  [FAIL] new migration: latest=0010, CKEditor5Field=0
[EVIDENCE: RED] grep "RichTextField|ckeditor_uploader|ckeditor\.fields" → 6 match runtime (settings, urls, models x3) + 4 di migrations/0001_initial.py
```

### GREEN
Setelah perubahan:

```
[EVIDENCE: GREEN] env\Scripts\python.exe manage.py check → exit 0 → "System check identified no issues (0 silenced)." (tanpa ckeditor.W001)
[EVIDENCE: GREEN] python task010_check.py (DJANGO_SETTINGS_MODULE=task010_sqlite_settings) → exit 0 → SUMMARY: 8/8 passed
  [PASS] system check: no ckeditor.W001
  [PASS] makemigrations --check: No changes detected in app 'otak_aplikasi'
  [PASS] migrate --plan: OK
  [PASS] admin forms: Pengumuman.deskripsi=CKEditor5Widget bundle=True; news.content=CKEditor5Widget bundle=True
  [PASS] findstatic: Found 'django_ckeditor_5/dist/bundle.js' here: env\Lib\site-packages\django_ckeditor_5\static\django_ckeditor_5\dist\bundle.js
  [PASS] grep runtime: 0 match
  [PASS] 0001 untouched: 0001_initial unmodified
  [PASS] new migration: 0011_alter_jurusan_deskripsi_lengkap_alter_news_content_and_more.py CKEditor5Field=3 dep0010=True
[EVIDENCE: GREEN] manage.py migrate --plan | Select-String '0011|Alter field' → otak_aplikasi.0011_alter_jurusan_deskripsi_lengkap_alter_news_content_and_more + Alter field deskripsi_lengkap/content/deskripsi (exit 0)
[EVIDENCE: GREEN] grep "ckeditor|CKEditor" di *.html → 0 match
```

### FIX ROUND (regresi verbose_name)
`CKEditor5Field('text', ...)` mengeset `verbose_name='text'` → label admin jadi "Text". Argumen posisional tidak wajib (`__init__(*args, config_name='default', **kwargs)`), jadi argumen dihapus dan migrasi 0011 diregenerasi (belum pernah diterapkan, tidak ada DB).

```
[EVIDENCE: RED] task010_check.py → exit 1 → SUMMARY: 8/9 passed
  [FAIL] verbose_name: news.content='text' (want 'content'); Jurusan.deskripsi_lengkap='text' (want 'deskripsi lengkap'); Pengumuman.deskripsi='text' (want 'deskripsi')
[EVIDENCE: GREEN] task010_check.py → exit 0 → SUMMARY: 9/9 passed
  [PASS] verbose_name: verbose_name OK
  [PASS] system check: no ckeditor.W001
  [PASS] makemigrations --check: No changes detected in app 'otak_aplikasi'
  [PASS] admin forms: Pengumuman.deskripsi=CKEditor5Widget bundle=True; news.content=CKEditor5Widget bundle=True
  [PASS] new migration: 0011_... CKEditor5Field=3 dep0010=True
[EVIDENCE: GREEN] manage.py check → exit 0 → "System check identified no issues (0 silenced)."
[EVIDENCE: GREEN] manage.py makemigrations --check --dry-run → exit 0 → "No changes detected"
[EVIDENCE: GREEN] manage.py migrate --plan → exit 0 → otak_aplikasi.0011_alter_jurusan_deskripsi_lengkap_alter_news_content_and_more
[EVIDENCE: GREEN] manage.py shell -c "..." → 'deskripsi' / 'content' / 'deskripsi lengkap'; widget admin Pengumuman & news = CKEditor5Widget
```

Migrasi 0011 hasil regenerasi: `django_ckeditor_5.fields.CKEditor5Field(blank=True, null=True)` — tanpa `verbose_name`.

Catatan environment: `migrate --plan`/`makemigrations` dijalankan dengan `DJANGO_SETTINGS_MODULE=task010_sqlite_settings` (settings proyek + DB sqlite) karena tidak ada server MySQL di lingkungan ini. `manage.py check` memakai settings asli.

### Deviasi brief (implementasi mengikuti kondisi repo)
- Nomor migrasi baru = `0011_...`, bukan `0002_...`; repo sudah punya migrasi 0001–0010. Migrasi 0001 tidak disentuh.
- Field rich text ketiga adalah `Pengumuman.deskripsi`, bukan `ektra.content` (`ektra.content` adalah `TextField` biasa, tidak pernah `RichTextField`). Total 3 `AlterField`: `Jurusan.deskripsi_lengkap`, `news.content`, `Pengumuman.deskripsi`.
- `CKEditor5Field` dipakai tanpa argumen posisional: `CKEditor5Field(config_name='default', blank=True, null=True)`, sehingga `verbose_name` tetap dari nama field ("Content"/"Deskripsi lengkap"/"Deskripsi").

## Catatan risiko
- Konten lama (HTML CKEditor 4) tetap tersimpan sebagai teks dan dapat diedit di CKEditor 5; tidak ada konversi data.
- Template publik masih meng-escape HTML (hasil TASK-007). Perbaikan tampilan konten rich text menunggu sanitizer saat simpan (mis. `nh3`), task terpisah — bukan bagian migrasi ini.
- Upload editor dibatasi `staff`; jangan set `any`.
- `django-ckeditor` lama tetap terpasang demi migrasi historis; jangan dihapus dari requirements tanpa menulis ulang riwayat migrasi.
- URL upload kini `/media/uploads/<name>`. Konten CKEditor 4 lama sudah memakai bentuk ini, jadi konsisten. Konten yang sempat disimpan selama bug `base_url` memakai `/media/<name>` (404) dan perlu upload ulang bila ada.

## Review

Reviewer: @reviewer. Commit `8f9a148` + fix `ab33887`. HEAD `ab33887`. Bukti diambil baru pada sesi ini.

[REVIEW: spec PASS]
[REVIEW: quality FAIL]

Verifikasi spec:
- [EVIDENCE: FULL] `git show --stat 8f9a148 ab33887` → hanya file scope: requirements.txt, web_smknj/{settings,urls,storage}.py, otak_aplikasi/models.py, migrasi 0011, task file. `git diff --name-only 8f9a148^ ab33887 -- "*.html"` → kosong; `-- otak_aplikasi/migrations/` → hanya 0011.
- [EVIDENCE: FULL] `settings.py`: `'django_ckeditor_5'` di INSTALLED_APPS (baris 43), `ckeditor`/`ckeditor_uploader` hilang, `CKEDITOR_5_FILE_STORAGE/CONFIGS/FILE_UPLOAD_PERMISSION='staff'/ALLOW_ALL_FILE_TYPES=False` ada, `CKEDITOR_UPLOAD_PATH` + `CKEDITOR_CONFIGS` hilang, tanpa `SILENCED_SYSTEM_CHECKS`.
- [EVIDENCE: FULL] `urls.py:48` `path('ckeditor5/', include('django_ckeditor_5.urls'))`; reverse `ck_editor_5_upload_file` → `/ckeditor5/image_upload/`. `storage.py` → `location=D:\website-smknj\media\uploads`.
- [EVIDENCE: FULL] `models.py`: 3 `CKEditor5Field(config_name='default', blank=True, null=True)` tanpa argumen posisional; verbose_name tetap `content` / `deskripsi lengkap` / `deskripsi`. Migrasi 0011: 3 `AlterField`, depends `0010_...`, `CKEditor5Field` tanpa `verbose_name`.
- [EVIDENCE: FULL] `requirements.txt`: `django-ckeditor-5==0.2.20` + `django-ckeditor==6.7.1  # migration history only: 0001_initial imports ckeditor.fields`; venv terpasang 0.2.20 dan 6.7.1.
- [EVIDENCE: FULL] `task010_check.py` → EXIT=0 → `SUMMARY: 9/9 passed` (isi dibaca: 9 cek nyata, bukan echo; kelemahan cakupan lihat finding Low).
- [EVIDENCE: FULL] `manage.py check` → EXIT=0 → `System check identified no issues (0 silenced).` tanpa `ckeditor.W001`; `makemigrations --check --dry-run` → EXIT=0 → `No changes detected`.
- [EVIDENCE: FULL] Grep repo: 0 match `RichTextField`/`ckeditor_uploader`/`ckeditor.fields` di luar `migrations/0001_initial.py`; 0 match `ckeditor` di `otak_aplikasi/templates`.
- [EVIDENCE: FULL] `sqlmigrate otak_aplikasi 0011` → hanya rebuild tabel (perilaku SQLite untuk AlterField); tipe kolom tetap `text`. Tidak ada perubahan skema DB nyata.
- [EVIDENCE: FULL] Probe reviewer: POST `/ckeditor5/image_upload/` anon → 403; staff → 200; SVG → 400 "File is not a valid image" (`ALLOW_ALL_FILE_TYPES=False` efektif); file mendarat di `media/uploads/`.

Findings:

[FINDING: High] web_smknj/storage.py — `CKEditor5Storage` hanya mengubah `location`, `base_url` tetap `MEDIA_URL` (`/media/`), sehingga `storage.url('probe.png')` → `/media/probe.png` padahal file tersimpan di `media/uploads/probe.png`. Probe: POST upload staff → `{"url": "/media/probe.png"}`; GET `/media/probe.png` → 404, GET `/media/uploads/probe.png` → 200. Akibatnya `imageUpload` di toolbar menghasilkan gambar rusak, dan URL tidak sama dengan CKEditor 4 (`/media/uploads/...`). Fix: set `base_url` juga, mis. `kwargs.setdefault('base_url', settings.MEDIA_URL.rstrip('/') + '/uploads/')` di `__init__` (jaga dukungan `MEDIA_URL` absolut), lalu buktikan `storage.url(name)` == `/media/uploads/<name>` dan GET URL itu 200.

[FINDING: Low] README.md:72 — tabel teknologi masih `django-ckeditor 6.7`, tidak mencerminkan runtime CKEditor 5. Fix: ganti baris Editor jadi `django-ckeditor-5 0.2.20 (CKEditor 5)` dan sebut `django-ckeditor 6.7` hanya untuk riwayat migrasi.

[FINDING: Low] web_smknj/settings.py:159 — `'width': '100%'` bukan kunci config CKEditor 5 (diabaikan diam-diam; warisan CKEditor 4). Fix: hapus `width`, atur lebar lewat CSS admin bila perlu.

[FINDING: Low] task010_check.py (temp, bukan repo) — cek `admin forms` hanya memastikan widget + bundle, tidak menguji URL hasil upload, sehingga 9/9 PASS meski `imageUpload` rusak. Fix: tambah assert `storage.url('x.png').startswith(settings.MEDIA_URL.rstrip('/') + '/uploads/')` dan satu round-trip POST upload.

### FIX ROUND 2 (High: base_url storage)

`CKEditor5Storage` kini menyetel `base_url` selaras `location`:

```python
kwargs.setdefault('base_url', settings.MEDIA_URL.rstrip('/') + '/uploads/')
```

`MEDIA_URL` dihormati (termasuk URL absolut), `location` tetap `MEDIA_ROOT/uploads` absolut. URL editor kembali `/media/uploads/<name>`, sama dengan path CKEditor 4 (`CKEDITOR_UPLOAD_PATH='uploads/'`).

```
[EVIDENCE: RED] task010_check.py → exit 1 → SUMMARY: 9/11 passed
  [FAIL] storage url: url=/media/probe.png expected=/media/uploads/probe.png location_abs=True
  [FAIL] upload roundtrip: url=/media/probe.png GET=404 on_disk=False
  (anon 403 dan SVG 400 sudah PASS pada run RED yang sama)
[EVIDENCE: GREEN] task010_check.py → exit 0 → SUMMARY: 11/11 passed
  [PASS] storage url: url=/media/uploads/probe.png expected=/media/uploads/probe.png location_abs=True
  [PASS] upload roundtrip: url=/media/uploads/probe.png GET=200 on_disk=True
  (anon POST → 403, SVG → 400, file probe dihapus setelah tes)
[EVIDENCE: GREEN] manage.py check → exit 0 → "System check identified no issues (0 silenced)."
[EVIDENCE: GREEN] manage.py makemigrations --check --dry-run → exit 0 → "No changes detected"
[EVIDENCE: GREEN] manage.py migrate --plan → exit 0 → otak_aplikasi.0011_alter_jurusan_deskripsi_lengkap_alter_news_content_and_more
[EVIDENCE: GREEN] media/uploads → 0 file probe tersisa setelah tes
```

Low findings reviewer — deferral, bukan bagian task ini:
- `README.md:72` tabel teknologi masih `django-ckeditor 6.7` — deferral (dokumentasi, task terpisah).
- `web_smknj/settings.py:159` `'width': '100%'` bukan kunci config CKEditor 5 — deferral (dihapus/ diganti CSS admin di task terpisah).
- `task010_check.py` cakupan upload — sudah ditambahkan di gate temp (`storage url` + `upload roundtrip`); script tidak di-commit, jadi perbaikan permanen menunggu gate repo.

## Status
[NEXT: @coder]
