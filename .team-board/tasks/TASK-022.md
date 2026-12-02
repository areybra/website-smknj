# TASK-022: Low security batch (dekompresi, cache key, header, sesi, secret)

## Brief
Tutup 5 temuan Low security yang murah dan terisolasi. Sisa Low yang butuh keputusan produk/operasional tetap deferral eksplisit.

## Perubahan
1. **Decompression bomb** — `ckeditor_image_upload` membungkus view paket: `Image.open().verify()` menangkap `Image.DecompressionBombError` → 400 JSON sebelum file disimpan. Route didaftarkan sebelum `include('django_ckeditor_5.urls')`.
2. **Cache key mentah** — `cache_key_for()` meng-hash input user (SHA-256, 32 hex) untuk berita, pengumuman, ekstrakurikuler, fasilitas. Key panjang tetap dan tidak bisa disuntik.
3. **Content-Disposition** — `basename`, buang `\r`, `\n`, `"` dari nama file DB.
4. **Sesi** — `SESSION_COOKIE_AGE` default 12 jam (bisa override `DJANGO_SESSION_COOKIE_AGE`), bukan 14 hari.
5. **Secret** — startup gagal jelas (`ImproperlyConfigured`) bila `SECRET_KEY` kosong setelah `local_settings` dimuat.

## Deferral tetap
- `is_superuser` sebagai filter admin: butuh keputusan izin produk (permission kustom) sebelum diubah.
- Media produksi via `django.views.static.serve`: deploy saat ini memakai Waitress langsung; pindah ke reverse proxy adalah perubahan operasional.
- Paket `django-ckeditor` 6.7.1: masih di-import migrasi historis `0001_initial`.
- Secret plaintext di `local_settings.py` (gitignored): pindah ke environment saat deploy.

## Evidence

### RED
Bomb PNG 30000×30000 (900 MP) → `Image.DecompressionBombError: ... exceeds limit of 178956970 pixels`. Cache key lama memuat input mentah tanpa batas.

### GREEN
`bomb_check.py` → POST `/ckeditor5/image_upload/` → **400** `{"error": "Gambar terlalu besar untuk diproses."}`.
`manage.py test otak_aplikasi` → 11 tests OK (termasuk `CacheKeyTests`: key ≤ 40 char, berbeda untuk input berbeda, tidak memuat input 50+ char).
`manage.py check` → exit 0.

## Status
[VERIFIED] (inline @conductor)
