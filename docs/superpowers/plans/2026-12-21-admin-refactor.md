# Admin Refactor Implementation Plan

**Goal:** Merapikan konfigurasi Django admin agar konsisten, mudah dirawat, dan tercakup test pengecekan otomatis.

**Architecture:** Semua model di `otak_aplikasi/admin.py` memakai `@admin.register` dengan konfigurasi eksplisit (`list_display`, `list_filter`, `search_fields`, `readonly_fields`, `fieldsets`, relasi queryset). Test baru di `otak_aplikasi/test_admin.py` melakukan smoke test halaman admin dan validasi referensi field.

**Tech Stack:** Django 4.2 admin, Django TestCase.

**Spec:** Proposal yang disetujui pengguna (percakapan 2026-12-21).

## Global Constraints
- Pertahankan perilaku yang sudah ada: inline jurusan, inline lampiran pengumuman, pembatasan pengumuman non-superuser, dan scoping `GaleriFotoInline`.
- Jangan mengubah field model atau membuat migrasi.
- Test yang sudah ada harus tetap lulus.

## Review Focus
- Semua halaman admin model `otak_aplikasi` harus 200 untuk superuser.
- Konfigurasi admin tidak boleh mereferensikan field yang sudah dihapus.
- Queryset admin tidak menimbulkan query berlebih untuk relasi utama.
- Pembatasan akses staff non-superuser tetap berjalan.

---

### Task 1: Smoke test dan validasi konfigurasi admin

**Files:**
- Create: `otak_aplikasi/test_admin.py`
- Test: `otak_aplikasi/test_admin.py`

- [ ] Tulis test yang membuat minimal satu objek untuk setiap model `otak_aplikasi`.
- [ ] Tulis test GET admin index, changelist, add, dan change untuk superuser.
- [ ] Tulis test validasi `list_display`, `list_filter`, `search_fields`, `readonly_fields`, `fieldsets`, `list_editable` terhadap field model.
- [ ] Jalankan test untuk memastikan test gagal sebelum refactor.

### Task 2: Refactor `otak_aplikasi/admin.py`

**Files:**
- Modify: `otak_aplikasi/admin.py`

- [ ] Ganti semua registrasi menjadi decorator `@admin.register`.
- [ ] Seragamkan nama class menjadi PascalCase.
- [ ] Tambahkan konfigurasi list/search/filter/readonly/fieldsets/queryset untuk seluruh model.
- [ ] Tambahkan `select_related`/`prefetch_related` pada admin yang menampilkan relasi.
- [ ] Pertahankan perilaku `PengumumanAdmin` dan `GaleriFotoInline`.

### Task 3: Verifikasi

- [ ] Jalankan `env/bin/python manage.py test otak_aplikasi`.
- [ ] Jalankan `env/bin/python manage.py check`.
- [ ] Jalankan `env/bin/python manage.py makemigrations --check --dry-run`.
