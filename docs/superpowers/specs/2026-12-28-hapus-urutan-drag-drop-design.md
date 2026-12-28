# Hapus Input Urutan dan Drag-and-Drop Admin

**Tanggal:** 2026-12-28

**Status:** Disetujui

## Tujuan

Admin tidak menampilkan input angka `urutan`. Dua daftar yang membutuhkan urutan manual memakai drag-and-drop. Daftar lain memakai urutan otomatis dari data yang bermakna.

## Kebutuhan

- `Layanan` dan `AnggotaTimRedaksi` tetap menyimpan kolom internal `urutan`.
- Form tambah, form ubah, daftar, dan aksi massal tidak menampilkan input angka `urutan`.
- Admin mengubah urutan `Layanan` dan `AnggotaTimRedaksi` dengan drag-and-drop. Perubahan langsung disimpan.
- Hanya pengguna dengan izin change yang boleh mengubah urutan. Endpoint reorder menerima POST, memakai CSRF, dan menolak daftar ID yang tidak lengkap.
- `Kelas` tidak memiliki field `urutan`. Urutan otomatis: `tingkat`, `nama`, `id`.
- `GaleriFoto` tidak memiliki field `urutan`. Urutan otomatis: `halaman`, `section`, `id`.
- `FotoTalent` memakai field `section` eksplisit. Form admin menampilkan `section`. Inline talent tetap memaksa `HERO`, dan inline kegiatan tetap memaksa `GALERI`.
- `StrukturSekolah` tidak memiliki field `urutan`. Urutan diturunkan dari jabatan kanonik: Kepala Sekolah, Waka sesuai `WAKA_BIDANG`, Kaprodi sesuai urutan `Jurusan`, Kepala TU, Staf TU sesuai `STAF_TU_BIDANG`, lalu jabatan lain. Nilai seri diurutkan dengan `id`.
- Anggota tim redaksi di detail berita tetap diurutkan dengan `urutan`, `id`.
- Perintah seed dan import tidak lagi mengisi field `urutan` yang dihapus. Import tetap menentukan urutan `Layanan` dari ID sumber.

## Non-Goals

- Tidak membuat UI urutan generik untuk semua model.
- Tidak menambah kolom urutan di form atau daftar admin.
- Tidak mempertahankan nilai `urutan` lama untuk model yang beralih ke urutan otomatis.
- Tidak mengubah urutan relasi lain yang sudah memakai field bermakna.

## Pendekatan yang Dipilih

Gunakan pendekatan campuran. `Layanan` dan `AnggotaTimRedaksi` memakai `SortableAdminMixin`. Mixin menyediakan template change list kustom, endpoint `reorder/`, dan script vanilla `static/js/admin-drag-reorder.js`. Drag-and-drop aktif saat daftar menampilkan seluruh data tanpa filter, pencarian, atau urutan kolom. Server menolak daftar ID yang tidak sama dengan seluruh queryset objek. Server menetapkan nilai `urutan` `0..n-1` dalam satu transaksi.

`Kelas` dan `GaleriFoto` menghapus field `urutan` lewat migrasi. Urutan otomatis memakai `Meta.ordering`. `StrukturSekolah` memakai helper pengurutan di `struktur.py` agar view, chatbot, dan pilihan jabatan konsisten. `FotoTalent` berhenti menurunkan `section` dari `urutan`.

Alternatif yang ditolak:

1. Menyembunyikan input `urutan` saja: urutan tetap sulit diatur dan rawan bentrok.
2. Drag-and-drop untuk semua model: urutan turunan menjadi manual dan tidak konsisten.
3. Menambah dependensi sortable JavaScript: tidak perlu untuk dua daftar sederhana.

## Rincian Teknis

### Drag-and-drop admin

- `SortableAdminMixin` berada di `otak_aplikasi/admin_sorting.py`.
- Mixin memakai `change_list_template = "admin/sortable_change_list.html"`.
- Mixin menambah URL `reorder/` dengan nama `admin:otak_aplikasi_<model>_reorder`.
- Endpoint reorder hanya menerima POST. Endpoint memeriksa `has_change_permission`.
- Endpoint menerima JSON `{"ids": [id, ...]}`. Daftar harus berisi semua ID pada queryset admin tanpa duplikat.
- Endpoint mengembalikan `200 {"ok": true}` setelah berhasil. Endpoint mengembalikan `400` untuk daftar tidak valid dan `403` untuk pengguna tanpa izin.
- Mixin memakai `list_per_page = 1000`. Jumlah data `Layanan` dan anggota tim redaksi diharapkan jauh di bawah batas ini.
- Template menambahkan drag handle pada setiap baris dan teks bantuan singkat. Template memuat `js/admin-drag-reorder.js`.
- Script memakai HTML5 drag-and-drop tanpa dependensi. Script mengirim ID baris sesuai urutan baru. Script menampilkan pesan gagal bila server menolak permintaan.
- Drag handle nonaktif saat filter, pencarian, atau pengurutan kolom aktif. Kondisi ini mencegah perubahan urutan parsial.
- Kolom `urutan` hilang dari `list_display`, `list_editable`, `fields`, dan `fieldsets` pada kedua admin.

### Urutan otomatis

- `Kelas.Meta.ordering = ("tingkat", "nama", "id")`. Semua query dan admin memakai urutan itu.
- `GaleriFoto.Meta.ordering = ["halaman", "section", "id"]`. Query galeri, CTA, kegiatan jurusan, dan inline memakai urutan itu.
- `FotoTalentAdminForm` menampilkan `section`. Validasi `GaleriFoto.clean()` menolak section yang tidak cocok dengan halaman.
- `FotoTalent.save()` tidak mengubah `section`.
- `struktur.py` menyediakan helper pengurutan node struktur. Helper memakai peringkat jabatan kanonik dan urutan `Jurusan` untuk Kaprodi.
- View `struktur_sekolah`, `radja._section_struktur`, pilihan jabatan, dan pencarian root memakai helper atau urutan deterministik `id`.
- `sync_struktur_sekolah` hanya mengatur relasi `induk` dan tidak menulis peringkat numerik.

### Data dan dokumentasi

- Satu migrasi menghapus field `urutan` dari `Kelas`, `GaleriFoto`, dan `StrukturSekolah`.
- Perintah `seed_dummy`, `seed_struktur_dummy`, dan `import_datalama` disesuaikan dengan field baru.
- `README.md` dan `docs/pages.md` menjelaskan drag-and-drop untuk tim redaksi dan urutan otomatis untuk model lain.
- Test admin memastikan form tidak memiliki input `urutan`, form talent memiliki `section`, endpoint reorder memeriksa izin dan daftar ID, dan halaman admin tetap tampil.

## File Terdampak

- `otak_aplikasi/models.py` dan migrasi baru.
- `otak_aplikasi/admin.py` dan `otak_aplikasi/admin_sorting.py`.
- `otak_aplikasi/templates/admin/sortable_change_list.html`.
- `static/js/admin-drag-reorder.js` dan CSS admin bila diperlukan.
- `otak_aplikasi/struktur.py`, `otak_aplikasi/views.py`, `otak_aplikasi/radja.py`.
- `otak_aplikasi/management/commands/seed_dummy.py`, `seed_struktur_dummy.py`, `import_datalama.py`.
- Test terkait di `otak_aplikasi/tests.py`, `test_admin.py`, `test_new_models.py`, `test_features_datalama.py`, `test_import_datalama.py`, `test_struktur_otomatis.py`.
- `README.md` dan `docs/pages.md`.

## Verifikasi

- Jalankan `manage.py test otak_aplikasi`.
- Jalankan `manage.py check` dan `manage.py makemigrations --check --dry-run`.
- Uji drag-and-drop `Layanan` dan `AnggotaTimRedaksi` di browser. Pastikan urutan tersimpan setelah muat ulang.
- Uji form `FotoTalent`: pilih halaman dan section, lalu simpan. Pastikan inline tetap memaksa section.
- Uji halaman struktur sekolah dan jawaban Radja tentang struktur. Pastikan urutan jabatan konsisten.
- Uji pembatasan akses endpoint reorder dengan pengguna tanpa izin change.
