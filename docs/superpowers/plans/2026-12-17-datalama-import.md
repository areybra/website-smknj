# Import Data Lama (Laravel) ke Website Django SMK Nurul Jadid

**Goal:** Mengganti data dummy dengan data dari `datalama/smkf7622_new_website.sql` dan menambahkan fitur lama yang dipertahankan (layanan, identitas sekolah, profil, visi-misi, kata alumni global, kepala sekolah, cek kelulusan siswa).

**Architecture:** Impor data lama ke skema Django baru melalui command manajemen `import_datalama`. Model baru ditambahkan untuk fitur lama yang belum ada. Semua field gambar dan PDF dikosongkan saat impor, lalu diisi manual lewat Django Admin. Fitur galeri foto/video tidak diimpor.

**Tech Stack:** Django 4.2, SQLite lokal, Tailwind CSS existing, Django Admin Jazzmin.

## Global Constraints

- Jangan menyalin/mengisi file gambar atau PDF dari data lama. Semua field gambar/PDF = kosong (NULL/blank).
- Data dummy yang bersesuaian dengan data lama dihapus dan diganti data lama.
- Fitur yang tidak ada di DB lama (pengumuman, ekstrakurikuler, fasilitas lab, kontak sosial, galeri) dikosongkan.
- Tidak mengubah `seed_dummy.py` kecuali diperlukan.
- Format konten lama (plain text `\r\n`) dikonversi ke HTML paragraf untuk field CKEditor.
- Command import harus idempoten dan mendukung `--dry-run`.
- Pertahankan styling Tailwind dan pola template yang sudah ada. Jangan merusak test yang sudah ada.

## Task 1 — Model, Migrasi, Admin, Signals

**Files:**
- Modify: `otak_aplikasi/models.py`
- Modify: `otak_aplikasi/admin.py`
- Modify: `otak_aplikasi/signals.py`
- Create: `otak_aplikasi/migrations/0016_....py` (via `makemigrations`)
- Create: `otak_aplikasi/test_new_models.py`

**Model baru:**
- `Layanan`: `icon` CharField(100, blank), `nama` CharField(200), `deskripsi` TextField(blank), `urutan` PositiveSmallIntegerField(default=0), timestamps. Meta ordering `['urutan', 'id']`.
- `IdentitasSekolah`: field teks semua blank=True: `nama`, `tahun_berdiri`, `tahun_beroperasi`, `nsm`, `npsn`, `npwp`, `status_akreditasi`, `yayasan_penyelenggara`, `nomer_telepon`, `email`, `website`, `alamat`, `desa`, `kecamatan`, `kota`, timestamps.
- `ProfilSekolah(ImageCompressedModel)`: `kalimat` TextField(blank), `foto` ImageField(upload_to='profil_sekolah/', blank=True, null=True), timestamps.
- `VisiMisi(ImageCompressedModel)`: `kalimat` TextField(blank), `foto` ImageField(upload_to='visi_misi/', blank=True, null=True), timestamps. Property `visi_text` dan `misi_items` untuk mem-parsing format lama (`Visi\n...\nMisi\n1. ... 2. ...`).
- `KataAlumni(ImageCompressedModel)`: `nama` CharField(200), `pekerjaan` CharField(255, blank), `pesan` TextField, `foto` ImageField(upload_to='alumni/', blank=True, null=True), timestamps. Meta ordering `['id']`.
- `Siswa`: `nama` CharField(200), `nisn` CharField(40, db_index=True), `tanggal_lahir` DateField, `status_kelulusan` CharField(20, choices LULUS/TIDAK LULUS, default LULUS), `pdf_skl` FileField(upload_to='pdf_skl/', blank=True, null=True), `keterangan` TextField(blank), timestamps.

**Field baru pada model lama:**
- `Jurusan.tujuan = models.TextField(blank=True, null=True)`
- `Kompetensi.deskripsi = models.TextField(blank=True, default='')`
- `StaffDanGuru.masa_jabatan = models.CharField(max_length=100, blank=True, null=True)`

**Admin:** daftarkan semua model baru. `Siswa` pakai list_display (nama, nisn, tanggal_lahir, status_kelulusan), search_fields, list_filter. `Layanan` list_display + list_editable urutan. `KataAlumni`, `ProfilSekolah`, `VisiMisi`, `IdentitasSekolah` terdaftar.

**Signals:** tambahkan receiver post_save/post_delete untuk semua model baru agar `cache.clear()`.

**Tests:** `test_new_models.py` menguji parsing `VisiMisi`, default model, registrasi admin, dan field baru ada.

## Task 2 — Command Import `import_datalama`

**Files:**
- Create: `otak_aplikasi/management/commands/import_datalama.py`
- Create: `otak_aplikasi/test_import_datalama.py`

**Interface:**
- `python manage.py import_datalama [--dump PATH] [--dry-run]`
- Default dump: `settings.BASE_DIR / 'datalama' / 'smkf7622_new_website.sql'`.
- `--dry-run` hanya memvalidasi & mencetak jumlah baris tiap tabel, tidak menulis DB.
- Error jelas via `CommandError` jika file dump tidak ada / tabel tidak ditemukan.

**Perilaku (atomic):**
1. Parse INSERT dari SQL dump untuk tabel: `berita`, `program_keahlian`, `layanan`, `identitas_sekolah`, `profil_sekolah`, `visi_misi`, `kata_alumni`, `kepala_sekolah`, `siswa`.
2. Hapus seluruh data konten dummy: `news`, `newsCategory`, `Jurusan`, `GaleriFoto`, `StaffDanGuru`, `StrukturSekolah`, `Pengumuman`, `categoryPengumuman`, `FilePengumuman`, `ektra`, `ektraCategory`, `FasilitasLab`, `PeralatanLab`, `SchoolStatistics`, `KontakSosial`, `MataPelajaran`, serta model baru.
   - Perhatikan urutan hapus agar tidak melanggar FK.
3. Import:
   - `berita` → `news` + `newsCategory` (kategori apa adanya; NULL/empty → "Umum"). `content` = paragraf HTML dari `kalimat` (escape + `<p>` per paragraf). `view_count = akses`. `image = None`. Simpan `created_at`/`updated_at` lama via `.update()`.
   - `program_keahlian` → `Jurusan` (nama, kode_jurusan=singkatan, slug, deskripsi_singkat, deskripsi_lengkap HTML, tujuan). `kompetensi` multiline dipecah per baris `judul : deskripsi` → `Kompetensi` (tipe='Hard'). `prospek_karir` multiline → `ProspekKarir` (posisi, deskripsi, rata_gaji=''). Semua field gambar kosong.
   - `layanan` → `Layanan` urut sesuai id.
   - `identitas_sekolah` → `IdentitasSekolah` (1 row).
   - `profil_sekolah` → `ProfilSekolah` (1 row, foto None).
   - `visi_misi` → `VisiMisi` (1 row, foto None).
   - `kata_alumni` → `KataAlumni` (foto None).
   - `kepala_sekolah` → `StaffDanGuru` (jabatan='Kepala Sekolah', pendidikan='', deskripsi='', masa_jabatan=old, image None) + `StrukturSekolah` root (induk=None, urutan=0, aktif=True, foto=None).
   - `siswa` → `Siswa` (field sesuai, pdf_skl=None, timestamps dipertahankan).
4. `cache.clear()` di akhir.

**Tests:** gunakan dump fixture kecil di tmp; uji dry-run tidak mengubah DB, import menghasilkan count & field benar, gambar/PDF kosong, idempoten saat dijalankan dua kali, data dummy lama hilang. Jalankan juga command pada dump asli setelah selesai (counts: 35 berita, 6 jurusan, 4 layanan, 1 identitas, 1 profil, 1 visi_misi, 4 kata_alumni, 1 kepala/structure, 229 siswa).

## Task 3 — Halaman & Fitur Lama

**Files:**
- Modify: `otak_aplikasi/views.py`
- Modify: `otak_aplikasi/urls.py`
- Modify: `web_smknj/context_processors.py`
- Modify: `otak_aplikasi/templates/layouts/navbar.html`
- Modify: `otak_aplikasi/templates/layouts/footer.html`
- Modify: `otak_aplikasi/templates/index.html`
- Modify: `otak_aplikasi/templates/profil/profil_sekolah.html`
- Create: `otak_aplikasi/templates/kelulusan/kelulusan.html`
- Create: `otak_aplikasi/test_features_datalama.py`

**Detail:**
- `beranda`: tambahkan context `layanan_list`, `kata_alumni_list`, `visi_misi`, `identitas_sekolah`.
- `profil`: context `profil_sekolah`, `visi_misi`, `identitas_sekolah`.
- `context_processors.global_navbar_data`: tambahkan `identitas_sekolah` (first or None).
- Halaman `/kelulusan/` (`name='kelulusan'`): view `cek_kelulusan`, form GET `q`, cari `Siswa` by `nama__icontains` atau `nisn__icontains`; context `query`, `hasil_list`, `sudah_mencari`. Template menampilkan status, keterangan, dan tautan unduh PDF hanya jika `pdf_skl` ada; empty state jelas.
- Navbar: tambah link "Cek Kelulusan" (desktop & mobile) ke `/kelulusan/`; jangan hapus link existing.
- Footer / profil / beranda: gunakan `identitas_sekolah` bila ada, fallback ke teks existing.
- Beranda: tambahkan section Layanan (dari `layanan_list`, pakai ikon FontAwesome existing `item.icon`; fallback ikon Material jika kosong) dan section Kata Alumni (dari `kata_alumni_list`, foto fallback avatar inisial/placeholder; jangan mengarang data).
- Profil: tampilkan `profil_sekolah.kalimat` dan `visi_misi` dari DB (visi_text & misi_items), fallback ke teks hardcoded existing bila kosong.
- Tests: gunakan `TestCase`/`Client` dengan setup data model. Uji `/` menampilkan layanan dan nama alumni; `/profil-sekolah/` menampilkan kalimat profil & visi; `/kelulusan/` mencari by nama/NISN dan menampilkan status, PDF link hanya jika file ada; admin registered.

## Verifikasi Akhir

- `env/bin/python manage.py check`
- `env/bin/python manage.py makemigrations --check --dry-run`
- `env/bin/python manage.py test otak_aplikasi`
- `env/bin/python manage.py import_datalama`
- Cek HTTP 200 halaman `/`, `/profil-sekolah/`, `/kelulusan/`, `/program-studi/`, `/berita/`, `/admin/login/`.
- Cek data counts di DB lokal.
