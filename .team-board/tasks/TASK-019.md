# TASK-019: Test regresi permanen (QA)

## Brief
QA sebelumnya hanya memakai skrip sementara di `%TEMP%`; repo punya 0 test. Tambah suite permanen yang berjalan di `manage.py test` (MySQL test DB) untuk menutup risiko regresi keamanan inti.

## Files
- otak_aplikasi/tests.py
- web_smknj/urls.py (dynamic sensitive media dir)

## Cakupan
- Token unduhan: token valid 200, id numerik 404, token acak 404, token unik.
- Upload CKEditor: PNG valid 200, >5 MB 400, SVG 400, anon 403.
- Rate limit: kontak ke-6 429, GET bebas, admin login ke-6 429.
- Kontak invalid: 200 + pesan.
- Pagination fasilitas: 0 `UnorderedObjectListWarning`.
- Media: file publik 200; path `pengumuman/files`, backslash, traversal → Http404.

## Perubahan produksi
`serve_media` menghitung direktori sensitif per request dari `settings.MEDIA_ROOT`, bukan konstanta import-time, agar override/test/config berubah benar. Perilaku produksi identik.

## Test
`env\Scripts\python.exe manage.py test otak_aplikasi` → 8 tests OK di MySQL (`test_smknj`).

## Evidence

### RED
QA: 0 test di repo; `manage.py test` → `NO TESTS RAN`.

### GREEN
`manage.py test otak_aplikasi --verbosity 2` → `Ran 8 tests ... OK`, exit 0, DB uji `test_smknj` dibuat dan dihapus.

## Status
[VERIFIED] (inline @conductor)
