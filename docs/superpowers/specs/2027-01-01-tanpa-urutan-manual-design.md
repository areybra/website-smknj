# Tanpa Input Urutan Manual untuk Tabel Baru — Design Doc

Tanggal: 2027-01-01
Status: Disetujui

## Tujuan

Aturan proyek: model baru tidak menampilkan input `urutan` manual di form admin. Urutan data diatur lewat drag-and-drop atau urutan kanonik berbasis jabatan/peran.

`TrainerMikroTik` adalah tabel baru yang masih memakai input `urutan` manual. Perbaiki tabel ini sekarang dan catat aturannya di `AGENTS.md`.

## Non-Goals

- Tidak mengubah model `TrainerMikroTik` di database. Field `urutan` tetap dipakai internal oleh mekanisme drag-and-drop.
- Tidak mengubah `Layanan` dan `AnggotaTimRedaksi` karena keduanya sudah memakai drag-and-drop.
- Tidak menambah drag-and-drop untuk `StrukturSekolah` karena urutannya sudah kanonik berbasis jabatan.

## Pendekatan

Pilihan yang dipakai: `SortableAdminMixin` yang sudah ada di `otak_aplikasi/admin_sorting.py`. Mekanisme ini menambah endpoint `reorder/` dan UI drag-and-drop di daftar admin.

Alasan: pola ini sudah dipakai `Layanan` dan `AnggotaTimRedaksi`, jadi tidak ada komponen baru. Urutan berbasis jabatan tidak cocok untuk trainer karena trainer tidak memiliki jabatan baku.

## Perubahan

### Admin `TrainerMikroTik`

File: `otak_aplikasi/admin.py`

- Warisi `SortableAdminMixin` sebelum `admin.ModelAdmin`.
- `list_display = ("thumbnail_preview", "nama", "sertifikasi", "aktif")` — kolom `urutan` dihapus dari daftar karena urutan diatur lewat drag-and-drop.
- `readonly_fields = ("created_at", "updated_at")`.
- `fieldsets`:
  - "Trainer": `nama`, `sertifikasi`, `deskripsi`, `image`, `aktif`.
  - "Waktu": `created_at`, `updated_at`.
- Field `urutan` tidak ada di `fieldsets`, sehingga tidak tampil di form tambah dan ubah.
- `list_filter`, `search_fields`, dan `ordering` tetap.

### Aturan proyek

File: `AGENTS.md`

Tambah bagian "Urutan data" dengan aturan:

1. Model baru tidak memakai input `urutan` manual di form admin.
2. Untuk urutan yang bisa diatur pengguna, pakai `SortableAdminMixin` dari `otak_aplikasi/admin_sorting.py`. Field `urutan` tetap di model, tetapi tidak masuk `fieldsets`.
3. Untuk urutan yang sudah baku, pakai urutan kanonik berbasis jabatan/peran seperti `otak_aplikasi/struktur.py`, tanpa field `urutan`.

## Pengujian

- Form tambah dan ubah trainer tidak memuat field `urutan`.
- Form trainer memuat `nama`, `sertifikasi`, `deskripsi`, `image`, `aktif`, `created_at`, `updated_at`.
- Daftar admin trainer memuat penanda drag-and-drop (`data-sortable-reorder`) dan URL reorder.
- Endpoint reorder trainer mengubah `urutan` sesuai urutan ID yang dikirim.
- Seluruh test `otak_aplikasi` lulus.
