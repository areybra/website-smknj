# TASK-013: Batas upload CKEditor 5 + header nosniff baseline (Medium/Low)

## Brief
Temuan specialist security-privacy:
1. `CKEDITOR_5_MAX_FILE_SIZE` tidak diset → upload staff tanpa batas ukuran ke `media/uploads/` (orphan permanen, pengisian disk).
2. `CKEDITOR_5_UPLOAD_FILE_TYPES` mengandalkan default paket; set eksplisit agar tidak berubah saat upgrade.
3. `SECURE_CONTENT_TYPE_NOSNIFF` hanya ada di `production_settings.py`, bukan baseline.

## Depends
TASK-010

## Files
- web_smknj/settings.py

## Interfaces
- `CKEDITOR_5_MAX_FILE_SIZE = 5` (MB, mengikuti satuan validator `django_ckeditor_5`).
- `CKEDITOR_5_UPLOAD_FILE_TYPES = ['jpg', 'jpeg', 'png', 'gif', 'webp']` (tanpa svg/html).
- `SECURE_CONTENT_TYPE_NOSNIFF = True` di `settings.py` (produksi sudah punya; tidak duplikasi konflik).
- Tidak mengubah permission upload (`staff`) atau `ALLOW_ALL_FILE_TYPES=False`.

## Test
- `manage.py check` → exit 0.
- `manage.py shell`: baca `settings.CKEDITOR_5_MAX_FILE_SIZE == 5`, tipe upload persis daftar di atas, `SECURE_CONTENT_TYPE_NOSNIFF is True`.
- Upload roundtrip: file 1 MB → 200; file > 5 MB → 400 dengan pesan error, bukan 500; SVG tetap 400; file probe dibersihkan.
- `manage.py check --deploy` tidak menambah warning baru.

## Evidence

### RED
`C:\Users\445\AppData\Local\Temp\opencode\task013_check.py` (settings override sqlite in-memory + MEDIA_ROOT temp, DB dev tidak disentuh) → exit 1 → 5/8 lulus:
```
FAIL CKEDITOR_5_MAX_FILE_SIZE == 5: '<UNSET>'
FAIL CKEDITOR_5_UPLOAD_FILE_TYPES exact: '<UNSET>'
PASS SECURE_CONTENT_TYPE_NOSNIFF is True: True   # default Django, belum eksplisit di settings.py
PASS 1 MB upload -> 200: status 200
FAIL 6 MB upload -> 400 (not 500): status 200 body b'{"url": "/media/uploads/big.png"}'
PASS SVG upload -> 400: status 400
PASS anonymous upload -> 403: status 403
PASS probe files cleaned
```

### GREEN
`python C:\Users\445\AppData\Local\Temp\opencode\task013_check.py` → exit 0 → 8/8 lulus:
```
PASS CKEDITOR_5_MAX_FILE_SIZE == 5: 5
PASS CKEDITOR_5_UPLOAD_FILE_TYPES exact: ['jpg', 'jpeg', 'png', 'gif', 'webp']
PASS SECURE_CONTENT_TYPE_NOSNIFF is True: True
PASS 1 MB upload -> 200: status 200
PASS 6 MB upload -> 400 (not 500): status 400 body b'{"error": {"message": "File should be at most 5 MB."}}'
PASS SVG upload -> 400: status 400
PASS anonymous upload -> 403: status 403
PASS probe files cleaned: created ['small.png'], dir remains False, repo []
```
`manage.py check` → exit 0 → "System check identified no issues (0 silenced)."
`manage.py check --deploy` → 6 warning (W004, W008, W009, W012, W016, W018). Baseline sebelum perubahan (settings tanpa `SECURE_CONTENT_TYPE_NOSNIFF` eksplisit) juga 6 warning dengan kode identik → tidak ada warning baru.
Upload 6 MB menghasilkan 400 + pesan, bukan 500. Permission `staff` dan `ALLOW_ALL_FILE_TYPES=False` tidak berubah.

## Catatan risiko
Batas 5 MB adalah kebijakan awal; naikkan hanya bila kebutuhan konten jelas. Orphan `media/uploads/` tetap perlu pembersihan berkala (di luar scope).

## Review
(isi oleh @reviewer)

## Status
[NEXT: @reviewer]
