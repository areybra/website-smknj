# TASK-015: Pagination fasilitas deterministik (Low, QA defect)

## Brief
QA menemukan `UnorderedObjectListWarning` pada pagination `FasilitasLab`: queryset tanpa `order_by`, sehingga urutan halaman tidak deterministik dan objek bisa muncul ganda/hilang antar halaman.

## Depends
TASK-002

## Files
- otak_aplikasi/views.py

## Interfaces
- `fasilitas()`: queryset `FasilitasLab` diberi `order_by` stabil (mis. `'nama_lab'`, atau `'-created_at', '-id'` bila model punya `created_at`).
- Tidak mengubah template, cache key, atau perilaku lain.
- Jangan menyentuh perubahan tak ter-commit lain di `views.py` (file bersih vs HEAD).

## Test
- `manage.py check` → exit 0.
- Render `/fasilitas/` dengan Django test client (sqlite sementara bila MySQL mati) → 200, tanpa `UnorderedObjectListWarning` (capture `warnings` saat memanggil view/paginator).
- Dua request berturut-turut → urutan `nama_lab` sama.
- `python -W error::django.utils.deprecation.UnorderedObjectListWarning` atau `warnings.catch_warnings(record=True)` → 0 warning pagination.

## Evidence

### RED
`.\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task015_check.py` (sqlite sementara, MySQL dev mati) → exit 1
```
D:\website-smknj\otak_aplikasi\views.py:73: UnorderedObjectListWarning: Pagination may yield inconsistent results with an unordered object_list: <class 'otak_aplikasi.models.FasilitasLab'> QuerySet.
paginator_warnings=1
view_status=200
view_warnings=1
view_warning_text=Pagination may yield inconsistent results with an unordered object_list: <class 'otak_aplikasi.models.FasilitasLab'> QuerySet.
order_1=['Zeta Lab', 'Alfa Lab', 'Delta Lab', 'Bravo Lab', 'Echo Lab', 'Charlie Lab']
order_2=['Zeta Lab', 'Alfa Lab', 'Delta Lab', 'Bravo Lab', 'Echo Lab', 'Charlie Lab']
order_sorted_by_nama_lab=False
RESULT=FAIL
```
Catatan: dua request kebetulan sama karena sqlite mengembalikan urutan insert; warning pagination yang jadi bukti utama.

### GREEN
`.\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task015_check.py` → exit 0
```
paginator_warnings=0
view_status=200
view_warnings=0
order_1=['Alfa Lab', 'Bravo Lab', 'Charlie Lab', 'Delta Lab', 'Echo Lab', 'Foxtrot Lab']
order_2=['Alfa Lab', 'Bravo Lab', 'Charlie Lab', 'Delta Lab', 'Echo Lab', 'Foxtrot Lab']
order_sorted_by_nama_lab=True
RESULT=PASS
```
`.\env\Scripts\python.exe manage.py check` → exit 0 → `System check identified no issues (0 silenced).`

Perubahan: `order_by('nama_lab', 'id')` — `id` sebagai tie-break agar urutan unik dan stabil. Cache key tidak berubah. DB dev tidak disentuh (script memakai settings sementara + sqlite `:memory:`).

## Catatan risiko
Cache halaman menyimpan `page_obj`; ordering stabil membuat cache konsisten. Masalah cache key dari input mentah tetap Low terpisah.

## Review
(isi oleh @reviewer)

## Status
[NEXT: @reviewer]
