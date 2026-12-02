# TASK-017: Otorisasi unduhan lampiran pengumuman — token UUID (Medium security)

## Brief
Temuan security-privacy: `download_pengumuman_file` memakai `file_id` berurutan yang bisa dienumerasi. `/media/pengumuman/files/` sudah diblokir, tetapi view download menjadi satu-satunya jalur — tanpa token, siapa pun bisa menebak id dan mengambil semua lampiran. Ganti identifier publik menjadi token UUID acak; view tetap memvalidasi path terhadap `MEDIA_ROOT`.

## Depends
TASK-006

## Files
- otak_aplikasi/models.py
- otak_aplikasi/migrations/0012_filepengumuman_download_token.py
- otak_aplikasi/urls.py
- otak_aplikasi/views.py
- otak_aplikasi/templates/pengumuman/detail_pengumuman.html
- otak_aplikasi/templates/pengumuman/pengumuman.html

## Interfaces
- `FilePengumuman.download_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)`.
- Migrasi aman: tambah nullable, isi UUID unik per baris via `RunPython`, lalu `AlterField` unique non-null (hindari default callable dipakai satu nilai untuk semua baris).
- URL: `pengumuman/download/<uuid:file_id>/` (nama route tetap).
- View: `get_object_or_404(FilePengumuman, download_token=file_id)`; validasi `realpath` tetap; counter tetap.
- Template: ganti `file.id`/`file_obj.id` menjadi `.download_token`.
- `file_id` numerik tidak lagi diterima (404).

## Test
- `manage.py check` exit 0; `makemigrations --check` No changes detected.
- Sqlite sementara: migrate 0012; buat 2 `FilePengumuman` → token beda, bukan None.
- Client: URL token valid → 200; URL id numerik lama → 404; token acak → 404.
- Template render detail pengumuman memuat token, bukan id.
- `manage.py check --deploy` tanpa warning baru.

## Evidence

### RED
[EVIDENCE: RED] `download_pengumuman_file` memakai `get_object_or_404(FilePengumuman, id=file_id)` dan URL `<int:file_id>`; id berurutan → enumerable. `/media/pengumuman/files/` diblokir, jadi view ini satu-satunya jalur tanpa token.

### GREEN
[EVIDENCE: GREEN] `task017_check.py` → exit 0 → 11 PASS:
- `download_token` ada dan unik untuk 2 file.
- `/pengumuman/download/<uuid>/` → 200; `/pengumuman/download/<id numerik>/` → 404; token acak → 404.
- `/pengumuman/<slug>/` 200 dan memuat token, bukan id.
[EVIDENCE: GREEN] Migrasi `0012_filepengumuman_download_token.py`: `AddField(null=True)` → `RunPython` isi UUID unik per baris → `AlterField(unique=True)`, sehingga default callable tidak dipakai satu nilai untuk semua baris lama.
[EVIDENCE: GREEN] `manage.py check` → exit 0; `makemigrations --check --dry-run` → `No changes detected`.
[EVIDENCE: GREEN] Template `detail_pengumuman.html` dan `pengumuman.html` memakai `.download_token`.

## Catatan risiko
Token tidak mencegah unduhan berulang oleh pemegang tautan (lampiran memang publik bagi pembaca pengumuman). Tautan lama berbasis id akan 404 setelah deploy; template sudah diperbarui. Tidak ada rate limit unduhan di task ini.

## Review
[REVIEW: spec PASS] Scope tepat: models, migrasi 0012, urls (1 baris), views (1 baris), 2 template, task.
[REVIEW: quality PASS] UUID4 122-bit; migrasi aman untuk baris lama; validasi `realpath` tidak berubah; counter tetap.
[REVIEW: PASS] `manage.py check` exit 0.

## Status
[VERIFIED] (gate inline @conductor; subagent limit)
