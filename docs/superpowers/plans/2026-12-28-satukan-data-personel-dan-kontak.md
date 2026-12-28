# Satukan Data Personel dan Kontak Sekolah Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Jadikan `Guru & Staff` sebagai sumber Kaprodi, pembina, dan struktur sekolah. Jadikan `IdentitasSekolah` sebagai sumber telepon, email, website, dan alamat.

**Architecture:** Empat migrasi berurutan memindahkan data lama ke relasi atau kolom baru sebelum menghapus kolom lama. Model, admin, view, template, chatbot, seed, dan import membaca sumber baru. `KontakSosial` hanya menyimpan kanal media sosial dan tautan lain. `IdentitasSekolah` membentuk kanal Telepon dan Email.

**Tech Stack:** Django 4.2, MySQL, Django Admin, Django Templates, Django test framework.

**Spec:** `docs/superpowers/specs/2026-12-28-satukan-data-personel-dan-kontak-design.md`

## Global Constraints

- Kerjakan hanya temuan 1, 2, 5, dan 7. Jangan ubah data alumni, fasilitas, dan mitra industri.
- Setiap migrasi memindahkan data sebelum menghapus kolom atau field lama.
- Migrasi memakai historical model. Migrasi tidak mengimpor model aplikasi.
- Jangan menambah dependensi atau aplikasi pihak ketiga.
- Fungsi `struktur_upload_path` dan `jurusan_kaprodi_upload_path` tetap ada.
- `StrukturSekolah` tetap tidak didaftarkan di admin.
- Jalankan perintah Python dengan `env/bin/python`.
- Jangan commit `.serena/` atau file untracked lain yang bukan bagian pekerjaan.
- Jalankan test yang disentuh setiap task sebelum commit.
- Commit setiap task setelah test lulus.

## Review Focus

- Backfill `0038` mengisi Kaprodi dari `kaprodi_nama` atau staf M2M berjabatan kanonik. Backfill tidak mengubah M2M staf yang sudah ada. Backfill mengisi email dan foto staf hanya bila kosong.
- Backfill `0039` mempertahankan nama pembina ke staf yang ada atau staf baru. Backfill `0040` menyimpan node id terkecil untuk guru duplikat dan memindahkan anak node tanpa guru ke leluhur valid.
- Migrasi `0041` tidak membuat baris `IdentitasSekolah` kosong pada database baru tanpa data kontak. Migrasi menghapus baris `KontakSosial` berawalan `mailto:` atau `tel:` dan mengisi `IdentitasSekolah` yang masih kosong.
- `delete_struktur_for_guru` tidak gagal karena `PROTECT`. Bila root Kepala Sekolah lain tidak ada, anak node menjadi root (`induk=None`).
- `views.kontak` menyiapkan `tautan_lokasi` pada semua jalur render. Formulir memakai `RECIPIENT_ADDRESS`, lalu `IdentitasSekolah.email`, tanpa alamat hardcode.
- Hapus test perilaku node tanpa guru atau node yatim lama. Ganti dengan test yang sesuai sumber data baru.

---

### Task 1: Kaprodi Jurusan dan Email Staf

**Files:**
- Modify: `otak_aplikasi/models.py` (`StaffDanGuru`, `Jurusan`)
- Create: `otak_aplikasi/migrations/0038_jurusan_kaprodi.py`
- Modify: `otak_aplikasi/admin.py` (`JurusanAdmin`, `StaffDanGuruAdmin`)
- Modify: `otak_aplikasi/templates/program/jurusan/detail_jurusan.html`
- Modify: `otak_aplikasi/radja.py` (`_section_jurusan`)
- Modify: `otak_aplikasi/test_admin.py`, `otak_aplikasi/tests.py`, `otak_aplikasi/test_new_models.py`, `otak_aplikasi/test_radja.py`

**Interfaces:**
- `StaffDanGuru.email = models.EmailField(blank=True, default='')`.
- `Jurusan.kaprodi = models.ForeignKey(StaffDanGuru, on_delete=models.SET_NULL, null=True, blank=True, related_name='jurusan_dipimpin')`.
- `JurusanAdmin` memakai `autocomplete_fields = ("kaprodi",)`, `list_select_related = ("kaprodi",)`, dan `search_fields` memuat `kaprodi__nama` serta `kaprodi__email`. Fieldset `Kaprodi & Kontak` memuat `kaprodi`, `kontak`, dan `gedung`.
- `StaffDanGuruAdmin` menampilkan `email` di fieldset `Identitas`. `search_fields` memuat `email`. Form tambah dan ubah staf menampilkan field `email`.
- Template detail jurusan membaca `jurusan.kaprodi.nama` dan `jurusan.kaprodi.email`. Inisial avatar memakai huruf pertama nama Kaprodi. Nilai kosong memakai teks `Belum ditentukan`.
- `radja._section_jurusan` memakai `select_related("kaprodi")` dan membaca `jurusan.kaprodi.nama` untuk field Kaprodi.
- Migrasi `0038` menjalankan urutan backfill berikut:
  1. Tambah `StaffDanGuru.email` dan `Jurusan.kaprodi`.
  2. Untuk setiap `Jurusan` dengan `kaprodi_nama` terisi, cari staf dengan `nama__iexact` dan id terkecil. Buat staf minimal bila tidak ada. Staf baru memakai `jabatan = f"Ketua Program Keahlian {kode_jurusan}"`, `deskripsi=""`, dan `pendidikan=""`. Tambahkan jurusan ke M2M `jurusan` staf baru. Isi `kaprodi`, salin `kaprodi_email` ke `staff.email` hanya bila kosong, dan salin `kaprodi_foto` ke `staff.image` hanya bila kosong. Jangan ubah M2M staf yang sudah ada.
  3. Untuk setiap `Jurusan` dengan `kaprodi_nama` kosong, cari staf terhubung lewat M2M `jurusan` dengan jabatan kanonik `Ketua Program Keahlian <kode_jurusan>` (normalisasi case dan spasi). Pilih id terkecil. Isi `kaprodi` bila ditemukan. Jangan buat staf baru.
  4. Hapus field `kaprodi_nama`, `kaprodi_email`, dan `kaprodi_foto`.

- [ ] **Step 1: Tulis test yang gagal**

Tambahkan di `otak_aplikasi/test_admin.py`:

```python
def test_jurusan_admin_uses_kaprodi_autocomplete(self):
    model_admin = admin.site._registry[Jurusan]
    self.assertIn("kaprodi", model_admin.autocomplete_fields)
    self.assertNotIn("kaprodi_nama", model_admin.search_fields)
    response = self.client.get(reverse("admin:otak_aplikasi_jurusan_add"))
    self.assertContains(response, 'name="kaprodi"')
    self.assertNotContains(response, 'name="kaprodi_nama"')
    self.assertNotContains(response, 'name="kaprodi_email"')
    self.assertNotContains(response, 'name="kaprodi_foto"')

def test_staff_admin_has_email_field(self):
    response = self.client.get(
        reverse("admin:otak_aplikasi_staffdanguru_change", args=[self.staff.pk])
    )
    self.assertContains(response, 'name="email"')
```

Tambahkan di `otak_aplikasi/tests.py`:

```python
def test_jurusan_detail_renders_kaprodi_from_staff(self):
    guru = StaffDanGuru.objects.create(
        nama="Kaprodi Uji", jabatan="Ketua Program Keahlian RPL",
        email="kaprodi@example.com", deskripsi="", pendidikan="S1",
    )
    self.jurusan.kaprodi = guru
    self.jurusan.save()
    response = self.client.get(reverse("program_studi_detail", args=[self.jurusan.slug]))
    self.assertContains(response, "Kaprodi Uji")
    self.assertContains(response, "kaprodi@example.com")

def test_jurusan_detail_shows_fallback_without_kaprodi(self):
    response = self.client.get(reverse("program_studi_detail", args=[self.jurusan.slug]))
    self.assertContains(response, "Belum ditentukan")
```

Tambahkan test model di `otak_aplikasi/test_new_models.py`:

- Dua jurusan dapat menunjuk staf Kaprodi yang sama.
- Menghapus staf membuat `Jurusan.kaprodi` menjadi `None`.
- `StaffDanGuru.email` default string kosong.

Perbarui setup `otak_aplikasi/test_radja.py` yang masih memakai `kaprodi_nama` agar membuat `StaffDanGuru` dan mengisi `Jurusan.kaprodi`. Pastikan test `_section_jurusan` menampilkan nama Kaprodi dari relasi tersebut.

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_new_models otak_aplikasi.test_admin otak_aplikasi.tests`

Expected: FAIL karena field `email` dan `kaprodi` belum ada, dan admin/template masih memakai field lama.

- [ ] **Step 3: Implementasikan model dan migrasi `0038`**

Ubah `StaffDanGuru` dan `Jurusan` di `otak_aplikasi/models.py`. Hapus `kaprodi_nama`, `kaprodi_email`, dan `kaprodi_foto`. Pertahankan helper upload lama.

Tulis `0038_jurusan_kaprodi.py` secara manual atau lewat `makemigrations` lalu tambahkan `RunPython`. Gunakan `apps.get_model("otak_aplikasi", ...)`. Normalisasi nama dan jabatan dengan helper lokal. Update field M2M memakai `staff.jurusan.add(jurusan)`.

- [ ] **Step 4: Implementasikan admin dan template**

Perbarui `JurusanAdmin`, `StaffDanGuruAdmin`, `otak_aplikasi/templates/program/jurusan/detail_jurusan.html`, dan `radja._section_jurusan`. Hapus semua rujukan ke field Kaprodi lama. Pastikan teks `Belum ditentukan` tetap tampil untuk nama atau email kosong.

- [ ] **Step 5: Jalankan test**

Run: `env/bin/python manage.py test otak_aplikasi.test_new_models otak_aplikasi.test_admin otak_aplikasi.tests otak_aplikasi.test_radja`

Expected: semua test lulus.

- [ ] **Step 6: Commit**

```bash
git add otak_aplikasi/models.py otak_aplikasi/migrations/0038_jurusan_kaprodi.py otak_aplikasi/admin.py otak_aplikasi/templates/program/jurusan/detail_jurusan.html otak_aplikasi/radja.py otak_aplikasi/test_admin.py otak_aplikasi/tests.py otak_aplikasi/test_new_models.py otak_aplikasi/test_radja.py
git commit -m "refactor: tautkan kaprodi jurusan ke guru dan staff"
```

---

### Task 2: Pembina Ekstrakurikuler sebagai Relasi Staf

**Files:**
- Modify: `otak_aplikasi/models.py` (`ektra`)
- Create: `otak_aplikasi/migrations/0039_ektra_pembina.py`
- Modify: `otak_aplikasi/admin.py` (`EktraAdmin`)
- Modify: `otak_aplikasi/views.py` (`ektrakurikuler`, `detail_ektrakurikuler`)
- Modify: `otak_aplikasi/templates/index.html`
- Modify: `otak_aplikasi/templates/program/ektrakurikuler/ektrakurikuler.html`
- Modify: `otak_aplikasi/templates/program/ektrakurikuler/detail_ektrakurikuler.html`
- Modify: `otak_aplikasi/radja.py` (`_section_ekstrakurikuler`)
- Modify: `otak_aplikasi/test_admin.py`, `otak_aplikasi/test_radja.py`, `otak_aplikasi/test_data_cleanup.py`, `otak_aplikasi/tests.py`, `otak_aplikasi/test_features_datalama.py`

**Interfaces:**
- `ektra.pembina = models.ForeignKey(StaffDanGuru, on_delete=models.SET_NULL, null=True, blank=True, related_name='ekstrakurikuler_dibina')`.
- Properti `ektra.pembina_nama` mengembalikan `self.pembina.nama` bila ada, selain itu `Belum ditentukan`.
- `EktraAdmin` memakai `autocomplete_fields = ("category", "pembina")`, `list_select_related = ("category", "pembina")`, `search_fields` memuat `pembina__nama`, dan `list_display` memuat `pembina`.
- View `ektrakurikuler` dan `detail_ektrakurikuler` memakai `select_related("category", "pembina")`.
- Semua tampilan pembina memakai `pembina_nama`. Teks `Belum ditentukan` selalu tampil saat relasi kosong.
- Migrasi `0039` menjalankan urutan ini:
  1. Rename field teks `pembina` menjadi `pembina_lama`.
  2. Tambah field `pembina` sebagai FK nullable.
  3. Untuk setiap `ektra` dengan `pembina_lama` tidak kosong, cari staf dengan `nama__iexact` dan id terkecil. Buat staf minimal dengan `jabatan = "Guru Mata Pelajaran"`, `deskripsi=""`, dan `pendidikan=""` bila tidak ada. Isi `ektra.pembina`.
  4. Hapus field `pembina_lama`.

- [ ] **Step 1: Tulis test yang gagal**

Tambahkan test model di `otak_aplikasi/tests.py` atau `otak_aplikasi/test_new_models.py`:

```python
def test_ektra_pembina_nama_uses_staff_or_fallback(self):
    kategori = ektraCategory.objects.create(name="Uji")
    tanpa = ektra.objects.create(
        title="Tanpa Pembina", kategori=kategori, lokasi="Aula",
        jadwal="13.00 - 15.00", hari="Jumat", type_ektra="Pilihan", tahun=2026,
    )
    self.assertEqual(tanpa.pembina_nama, "Belum ditentukan")
    guru = StaffDanGuru.objects.create(
        nama="Pembina Uji", jabatan="Guru Mata Pelajaran", deskripsi="", pendidikan="S1",
    )
    tanpa.pembina = guru
    tanpa.save()
    self.assertEqual(tanpa.pembina_nama, "Pembina Uji")
```

Tambahkan test admin di `otak_aplikasi/test_admin.py`:

- `EktraAdmin.autocomplete_fields` memuat `pembina`.
- `list_select_related` memuat `pembina`.
- `search_fields` memuat `pembina__nama`.
- Form tambah `ektra` menampilkan `name="pembina"` sebagai field relasi, bukan input teks bebas.

Tambahkan test halaman di `otak_aplikasi/tests.py`:

- Daftar dan detail ekstrakurikuler menampilkan nama pembina dari staf.
- Daftar dan detail ekstrakurikuler menampilkan `Belum ditentukan` saat pembina kosong.
- Beranda menampilkan `pembina_nama` pada preview ekstrakurikuler.

Perbarui semua test yang membuat `ektra(..., pembina="...")`. Ganti dengan `StaffDanGuru` dan set `pembina=staff` atau kosongkan untuk menguji fallback. Cari dengan `grep -rn "pembina=" otak_aplikasi/test*.py otak_aplikasi/tests.py`.

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests otak_aplikasi.test_admin otak_aplikasi.test_radja otak_aplikasi.test_data_cleanup otak_aplikasi.test_features_datalama`

Expected: FAIL karena `pembina` masih CharField dan belum ada `pembina_nama`.

- [ ] **Step 3: Implementasikan model, migrasi, admin, view, template, dan Radja**

Ubah model dan tulis migrasi `0039` dengan urutan rename, tambah, backfill, hapus. Perbarui `EktraAdmin`, kedua view terkait, tiga template, dan `_section_ekstrakurikuler` agar memakai `select_related("category", "pembina")` dan `item.pembina_nama`.

- [ ] **Step 4: Jalankan test**

Run: `env/bin/python manage.py test otak_aplikasi.tests otak_aplikasi.test_admin otak_aplikasi.test_radja otak_aplikasi.test_data_cleanup otak_aplikasi.test_features_datalama`

Expected: semua test lulus.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/models.py otak_aplikasi/migrations/0039_ektra_pembina.py otak_aplikasi/admin.py otak_aplikasi/views.py otak_aplikasi/radja.py otak_aplikasi/templates/index.html otak_aplikasi/templates/program/ektrakurikuler/ektrakurikuler.html otak_aplikasi/templates/program/ektrakurikuler/detail_ektrakurikuler.html otak_aplikasi/test_admin.py otak_aplikasi/test_radja.py otak_aplikasi/test_data_cleanup.py otak_aplikasi/tests.py otak_aplikasi/test_features_datalama.py
git commit -m "refactor: tautkan pembina ekstrakurikuler ke guru dan staff"
```

---

### Task 3: Struktur Sekolah Hanya Membaca Data Guru

**Files:**
- Modify: `otak_aplikasi/models.py` (`StrukturSekolah`)
- Create: `otak_aplikasi/migrations/0040_struktur_guru.py`
- Modify: `otak_aplikasi/struktur.py`
- Modify: `otak_aplikasi/signals.py`
- Modify: `otak_aplikasi/views.py` (`struktur_sekolah`)
- Modify: `otak_aplikasi/templates/profil/struktur_sekolah.html`
- Modify: `otak_aplikasi/templates/profil/partials/_struktur_card.html`
- Modify: `otak_aplikasi/templates/profil/partials/_struktur_card_body.html`
- Modify: `otak_aplikasi/tests.py`, `otak_aplikasi/test_struktur_otomatis.py`, `otak_aplikasi/test_data_cleanup.py`, `otak_aplikasi/test_radja.py`, `otak_aplikasi/test_new_models.py`

**Interfaces:**
- `StrukturSekolah.guru = models.OneToOneField(StaffDanGuru, on_delete=models.PROTECT, related_name='struktur_jabatan')`.
- Field `nama`, `jabatan`, dan `foto` dihapus.
- `nama_tampil` mengembalikan `self.guru.nama`. `jabatan_tampil` mengembalikan `canonical_jabatan(self.guru.jabatan)`. `foto_src` mengembalikan URL `self.guru.image` atau `None`.
- `__str__` memakai `jabatan_tampil` dan `nama_tampil`.
- Migrasi `0040` menjalankan urutan ini:
  1. Untuk node dengan `guru_id`, salin referensi `foto` ke `guru.image` bila `guru.image` kosong. Jangan timpa foto yang ada dan jangan hapus file.
  2. Untuk guru duplikat, simpan node id terkecil. Pindahkan semua anak node duplikat ke node simpan, lalu hapus node duplikat.
  3. Untuk node tanpa guru, proses dari anak terdalam. Pilih leluhur valid pertama yang memiliki guru, atau root (`None`) bila tidak ada. Pindahkan anak langsung ke leluhur itu, lalu hapus node tanpa guru.
  4. Ubah `guru` menjadi `OneToOneField` wajib dengan `PROTECT`.
  5. Hapus field `nama`, `jabatan`, dan `foto`.
- `sync_struktur_sekolah` mencari node dengan `StrukturSekolah.objects.filter(guru=guru)`. Node baru dibuat dengan `guru` dan `aktif=True`. Hapus pencocokan node yatim berdasarkan `jabatan`. Jangan tulis field lama.
- `get_jabatan_choices` membaca `node.guru.jabatan`.
- `delete_struktur_for_guru` mencari root lewat `guru__jabatan__iexact=JABATAN_KEPALA_SEKOLAH`. Bila root tidak ada, anak menjadi `induk=None`. Tidak ada promosi otomatis.
- `signals.py` menambahkan `StrukturSekolah` ke receiver cache.
- `views.struktur_sekolah`:
  - Ambil `Jurusan.objects.filter(kaprodi__isnull=False).select_related("kaprodi").order_by("id")`.
  - Ambil node aktif per guru dalam satu query.
  - Untuk setiap jurusan ber-Kaprodi, pakai node aktif milik guru Kaprodi bila ada; jika tidak, buat `StrukturSekolah(guru=kaprodi)` sementara.
  - Context `kaprodi` berisi node tampilan urut `Jurusan.id`.
  - `jurusan_units` berisi satu unit per jurusan ber-Kaprodi dengan `kaprodi`, `jurusan`, dan `mapel_groups`. Jurusan tanpa Kaprodi tidak membuat unit.
  - `stats['program'] = len(jurusan_units)`.
  - `pimpinan_root = roots[0]` bila roots ada, selain itu `None`.

- [ ] **Step 1: Tulis test yang gagal**

Perbarui test lama yang membuat `StrukturSekolah` tanpa `guru` atau memakai `nama`/`jabatan`. Buat helper `make_node(guru, induk=None, aktif=True)` di `otak_aplikasi/tests.py` yang membuat staf lalu node. Terapkan juga di `test_struktur_otomatis.py`, `test_data_cleanup.py`, `test_radja.py`, dan `test_new_models.py`.

Hapus test yang mengunci perilaku lama:

- `StrukturGuruFallbackTests.test_node_without_guru_uses_own_fields`.
- `test_node_without_guru_is_not_a_modal_trigger`.
- `test_admin_save_reuses_existing_orphan_node` ganti dengan test yang memastikan node baru dibuat berdasarkan `guru`, atau staf lama memakai node yang sudah ada.
- Test yang mengandalkan `StrukturSekolah.objects.create(nama=...)` harus memakai guru.

Tambahkan test baru:

```python
def test_struktur_sync_matches_node_by_guru(self):
    from .struktur import sync_struktur_sekolah
    guru = StaffDanGuru.objects.create(
        nama="Kepala Uji", jabatan="Kepala Sekolah", deskripsi="", pendidikan="S1",
    )
    sync_struktur_sekolah()
    sync_struktur_sekolah()
    self.assertEqual(StrukturSekolah.objects.filter(guru=guru).count(), 1)
    self.assertFalse(hasattr(StrukturSekolah, "nama"))
    self.assertFalse(hasattr(StrukturSekolah, "jabatan"))

def test_delete_kepala_sekolah_moves_children_to_root(self):
    from .struktur import delete_struktur_for_guru
    root_guru = StaffDanGuru.objects.create(
        nama="Kepala Uji", jabatan="Kepala Sekolah", deskripsi="", pendidikan="S1",
    )
    waka_guru = StaffDanGuru.objects.create(
        nama="Waka Uji", jabatan="Wakil Kepala Sekolah Bidang Kurikulum",
        deskripsi="", pendidikan="S1",
    )
    root = StrukturSekolah.objects.create(guru=root_guru)
    child = StrukturSekolah.objects.create(guru=waka_guru, induk=root)
    delete_struktur_for_guru(root_guru)
    child.refresh_from_db()
    self.assertIsNone(child.induk)

def test_struktur_page_kaprodi_comes_from_jurusan_kaprodi(self):
    guru = StaffDanGuru.objects.create(
        nama="Kaprodi Uji", jabatan="Guru Mata Pelajaran", deskripsi="", pendidikan="S1",
    )
    self.jurusan.kaprodi = guru
    self.jurusan.save()
    response = self.client.get(reverse("struktur_sekolah"))
    self.assertEqual(response.context["kaprodi"][0].guru, guru)
    self.assertEqual(response.context["stats"]["program"], 1)
    self.assertContains(response, "data-struktur-trigger")
```

Test tambahan yang wajib ada:

- `get_jabatan_choices` membaca jabatan dari `node.guru.jabatan`.
- `jurusan_units` tidak memuat jurusan tanpa Kaprodi.
- Dua jurusan dengan Kaprodi yang sama menghasilkan dua unit dengan urutan `Jurusan.id`.
- Hapus staf lewat admin dengan `PROTECT` berhasil dan node anak dipindahkan.
- `StrukturSekolah` tetap tidak terdaftar di admin.
- `foto_src` membaca `guru.image`.

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests otak_aplikasi.test_struktur_otomatis otak_aplikasi.test_data_cleanup otak_aplikasi.test_radja otak_aplikasi.test_new_models`

Expected: FAIL karena field lama masih ada, sync masih mencocokkan jabatan, dan view masih memakai node Kaprodi.

- [ ] **Step 3: Implementasikan model, migrasi, dan `struktur.py`**

Ubah `StrukturSekolah` dan tulis migrasi `0040`. Perbarui `sync_struktur_sekolah`, `get_jabatan_choices`, `delete_struktur_for_guru`, dan `sync_struktur_sekolah_if_needed` bila perlu. Pastikan `sort_struktur_nodes` memakai properti node.

- [ ] **Step 4: Implementasikan view, template, dan signal**

Perbarui `struktur_sekolah` sesuai interfacing. Perbarui tiga template agar selalu merender tombol dan modal, judul unit memakai `unit.jurusan.nama`, dan hapus cabang tanpa guru. Tambahkan `StrukturSekolah` ke receiver cache di `signals.py`.

- [ ] **Step 5: Jalankan test**

Run: `env/bin/python manage.py test otak_aplikasi.tests otak_aplikasi.test_struktur_otomatis otak_aplikasi.test_data_cleanup otak_aplikasi.test_radja otak_aplikasi.test_new_models otak_aplikasi.test_admin`

Expected: semua test lulus.

- [ ] **Step 6: Commit**

```bash
git add otak_aplikasi/models.py otak_aplikasi/migrations/0040_struktur_guru.py otak_aplikasi/struktur.py otak_aplikasi/signals.py otak_aplikasi/views.py otak_aplikasi/templates/profil/struktur_sekolah.html otak_aplikasi/templates/profil/partials/_struktur_card.html otak_aplikasi/templates/profil/partials/_struktur_card_body.html otak_aplikasi/tests.py otak_aplikasi/test_struktur_otomatis.py otak_aplikasi/test_data_cleanup.py otak_aplikasi/test_radja.py otak_aplikasi/test_new_models.py
git commit -m "refactor: jadikan data guru sumber tunggal struktur sekolah"
```

---

### Task 4: Sumber Tunggal Identitas dan Kontak

**Files:**
- Modify: `otak_aplikasi/models.py` (`IdentitasSekolah`, `KontakSosial`)
- Create: `otak_aplikasi/migrations/0041_kontak_sumber_tunggal.py`
- Modify: `web_smknj/context_processors.py`
- Modify: `otak_aplikasi/views.py` (`beranda`, `kontak`)
- Modify: `otak_aplikasi/radja.py` (`_section_identitas`, `_section_kontak`)
- Modify: `otak_aplikasi/templates/index.html`
- Modify: `otak_aplikasi/templates/layouts/navbar.html`
- Modify: `otak_aplikasi/templates/layouts/footer.html`
- Modify: `otak_aplikasi/templates/kontak/kontak.html`
- Modify: `otak_aplikasi/tests.py`, `otak_aplikasi/test_admin.py`, `otak_aplikasi/test_radja.py`, `otak_aplikasi/test_new_models.py`, `otak_aplikasi/test_features_datalama.py`

**Interfaces:**
- Properti `IdentitasSekolah.alamat_lengkap`: gabungan `alamat`, `desa`, `kecamatan`, `kota` yang tidak kosong, dipisah `, `, spasi berlebih dihapus.
- `telepon_href`: `f"tel:{self.nomer_telepon}"` bila terisi, selain itu `""`.
- `email_href`: `f"mailto:{self.email}"` bila terisi, selain itu `""`.
- `KontakSosial.Posisi` hanya `atas`, `kanan_atas`, `kanan_bawah`, `bawah`.
- `KontakSosial.POSISI_CLASS` tetap memuat kunci string `kiri_atas` dan `kiri_bawah` untuk item sintetis.
- `KontakSosial.clean()` menolak URL yang `url.strip().lower()` diawali `mailto:` atau `tel:`. Pesan error menyebut `IdentitasSekolah`. `full_clean()` atau form admin memicu validasi ini.
- `help_text` URL menjelaskan kanal telepon dan email diatur di `IdentitasSekolah`.
- Migrasi `0041` menjalankan urutan ini:
  1. Ambil `IdentitasSekolah` urut id pertama. Bila belum ada dan ada `KontakSosial` berawalan `mailto:` atau `tel:` (case-insensitive), buat satu `IdentitasSekolah` kosong. Bila belum ada dan tidak ada baris yang perlu dipindahkan, biarkan tabel kosong. Jangan hapus baris yang sudah ada.
  2. Untuk setiap `KontakSosial` urut id dengan URL `mailto:` atau `tel:`, isi `IdentitasSekolah.email` atau `nomer_telepon` dari sisa URL hanya bila kolom kosong. Hapus baris `KontakSosial` tersebut.
  3. Untuk baris tersisa dengan posisi `kiri_atas` atau `kiri_bawah`, pilih posisi belum terpakai dari urutan `atas`, `kanan_atas`, `kanan_bawah`, `bawah`. Jika keempat terpakai, pilih posisi dengan jumlah baris paling sedikit; seri mengikuti urutan tersebut.
  4. Ubah pilihan `posisi` menjadi empat posisi baru.
- `web_smknj/context_processors.py` menambah `kontak_sosial_aktif` berisi `KontakSosial.objects.filter(aktif=True).order_by("id")`. `identitas_sekolah` tetap tersedia.
- `views.beranda` membentuk `kontak_lingkaran` dari kanal aktif `KontakSosial`, lalu item Telepon (`posisi="kiri_atas"`, ikon `call`, `nama="Telepon"`, `url=identitas_sekolah.telepon_href`) bila telepon terisi, lalu item Email (`posisi="kiri_bawah"`, ikon `mail`, `nama="Email"`, `url=identitas_sekolah.email_href`) bila email terisi. Setiap item menyediakan atribut `nama`, `url`, `ikon`, dan `posisi_class`. `posisi_class` diambil dari `KontakSosial.POSISI_CLASS[posisi]`.
- View `kontak` menyiapkan helper context `tautan_lokasi`: kanal aktif pertama yang `nama`-nya `Lokasi` atau URL-nya memuat tautan Google Maps. Helper dipakai pada GET, error validasi POST, dan render akhir. Tujuan email memakai `settings.RECIPIENT_ADDRESS` bila terisi; bila kosong, `IdentitasSekolah.email`. Bila keduanya kosong, kirim dianggap gagal dan menampilkan pesan error biasa.
- Template `kontak.html` memakai `identitas_sekolah`, `tautan_lokasi`, dan `kontak_sosial_aktif`. Baris telepon/email/alamat kosong disembunyikan. Tautan telepon memakai `telepon_href`, email memakai `email_href`. Alamat menjadi tautan ke `tautan_lokasi` bila ada. Tombol `Lihat Lokasi` hanya tampil bila `tautan_lokasi` ada. Blok `Jam Operasional` dihapus. Bagian `Kanal Lain` tampil hanya bila `kontak_sosial_aktif` tidak kosong. Iframe peta tidak berubah.
- Navbar dan footer memakai loop `kontak_sosial_aktif` untuk ikon kanal. Tautan `http`/`https` membuka tab baru dengan `rel="noopener noreferrer"`. Blok ikon disembunyikan bila daftar kosong. Footer menampilkan alamat, telepon, dan email dari `identitas_sekolah`, menyembunyikan baris kosong, tanpa fallback hardcode.
- `radja._section_identitas` memakai `identitas.alamat_lengkap`. `_section_kontak` membaca telepon, email, website, dan alamat lengkap dari `IdentitasSekolah`, lalu kanal aktif `KontakSosial` urut id.

- [ ] **Step 1: Tulis test yang gagal**

Tambahkan di `otak_aplikasi/test_new_models.py`:

```python
def test_identitas_lengkap_dan_href(self):
    identitas = IdentitasSekolah.objects.create(
        nomer_telepon="+62 812", email="sekolah@example.com",
        alamat=" Jl. Uji ", desa="Desa", kecamatan="Kec", kota="Kota",
    )
    self.assertEqual(identitas.alamat_lengkap, "Jl. Uji, Desa, Kec, Kota")
    self.assertEqual(identitas.telepon_href, "tel:+62 812")
    self.assertEqual(identitas.email_href, "mailto:sekolah@example.com")

def test_kontak_sosial_rejects_mailto_and_tel(self):
    for url in ("mailto:a@example.com", "TEL:+6281", " MailTo:a@b.c"):
        with self.subTest(url=url):
            obj = KontakSosial(nama="Uji", url=url)
            with self.assertRaises(ValidationError) as ctx:
                obj.clean()
            self.assertIn("IdentitasSekolah", str(ctx.exception))

def test_kontak_sosial_position_choices_only_four(self):
    self.assertEqual(
        set(KontakSosial.Posisi.values),
        {"atas", "kanan_atas", "kanan_bawah", "bawah"},
    )
    self.assertIn("kiri_atas", KontakSosial.POSISI_CLASS)
    self.assertIn("kiri_bawah", KontakSosial.POSISI_CLASS)
```

Tambahkan test view di `otak_aplikasi/tests.py`:

- Beranda menampilkan kanal aktif dan dua item sintetis Telepon/Email dengan `url` sesuai href. Item disembunyikan bila telepon/email kosong.
- Beranda memakai `posisi_class` untuk item sintetis dan kanal `KontakSosial`.
- Halaman kontak GET, POST tidak valid, dan POST sukses memiliki context `tautan_lokasi` yang sama.
- Halaman kontak menyembunyikan telepon/email/alamat kosong, menampilkan alamat sebagai tautan hanya bila `tautan_lokasi` ada, dan tidak memuat `Jam Operasional`.
- Formulir mengirim ke `RECIPIENT_ADDRESS` bila terisi. Bila kosong, mengirim ke `IdentitasSekolah.email`. Bila keduanya kosong, `send` tidak dipanggil dan pesan error tampil.
- Navbar dan footer menampilkan kanal aktif dari `KontakSosial`; kanal nonaktif tidak tampil. Footer memakai identitas tanpa fallback hardcode.
- `test_home_renders_only_active_kontak_sosial` tetap lulus.

Tambahkan test di `otak_aplikasi/test_admin.py`:

- Form `KontakSosial` menolak `mailto:` dan `tel:` tanpa menyimpan perubahan.
- Form `KontakSosial` menerima URL media sosial dan empat posisi.
- Pilihan posisi form hanya empat posisi.

Tambahkan test Radja di `otak_aplikasi/test_radja.py` untuk memastikan `_section_identitas` dan `_section_kontak` memakai data baru.

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_new_models otak_aplikasi.test_admin otak_aplikasi.test_radja otak_aplikasi.tests otak_aplikasi.test_features_datalama`

Expected: FAIL karena properti dan pilihan baru belum ada, template masih memakai hardcode, dan `kontak` belum menyiapkan context.

- [ ] **Step 3: Implementasikan model dan migrasi `0041`**

Ubah `IdentitasSekolah` dan `KontakSosial` di `otak_aplikasi/models.py`. Tulis migrasi `0041` dengan urutan di Interfaces. Pastikan `IdentitasSekolah` tidak dibuat untuk database baru tanpa data kontak.

- [ ] **Step 4: Implementasikan context processor, view, Radja, dan template**

Perbarui `web_smknj/context_processors.py`, `views.beranda`, `views.kontak`, `radja.py`, `index.html`, `navbar.html`, `footer.html`, dan `kontak.html`. Hapus fallback hardcode `smknurja.paiton@gmail.com`, nomor WhatsApp hardcode, dan blok `Jam Operasional` di halaman kontak. Pastikan cache beranda memuat `kontak_lingkaran`.

- [ ] **Step 5: Jalankan test**

Run: `env/bin/python manage.py test otak_aplikasi.test_new_models otak_aplikasi.test_admin otak_aplikasi.test_radja otak_aplikasi.tests otak_aplikasi.test_features_datalama`

Expected: semua test lulus.

- [ ] **Step 6: Commit**

```bash
git add otak_aplikasi/models.py otak_aplikasi/migrations/0041_kontak_sumber_tunggal.py web_smknj/context_processors.py otak_aplikasi/views.py otak_aplikasi/radja.py otak_aplikasi/templates/index.html otak_aplikasi/templates/layouts/navbar.html otak_aplikasi/templates/layouts/footer.html otak_aplikasi/templates/kontak/kontak.html otak_aplikasi/tests.py otak_aplikasi/test_admin.py otak_aplikasi/test_radja.py otak_aplikasi/test_new_models.py otak_aplikasi/test_features_datalama.py
git commit -m "refactor: pusatkan identitas dan kontak sekolah pada satu sumber data"
```

---

### Task 5: Seed dan Import Mengikuti Model Baru

**Files:**
- Modify: `otak_aplikasi/management/commands/seed_dummy.py`
- Modify: `otak_aplikasi/management/commands/seed_struktur_dummy.py`
- Modify: `otak_aplikasi/management/commands/import_datalama.py`
- Modify: `otak_aplikasi/test_import_datalama.py`
- Modify: `otak_aplikasi/test_features_datalama.py`

**Interfaces:**
- `seed_dummy.handle` memakai urutan `jurusan → berita → pengumuman → staff → ektra → struktur`.
- `_seed_jurusan` tidak menulis field Kaprodi lama. Setelah `_seed_staff`, helper Kaprodi mencari staf berdasarkan nama. Bila belum ada, helper membuat staf minimal berjabatan `Ketua Program Keahlian <kode>` dan menautkan jurusan. Helper menyalin email dari data seed ke `StaffDanGuru.email` hanya bila email staf kosong. Lalu helper mengisi `Jurusan.kaprodi`.
- `_seed_ektra` berjalan setelah `_seed_staff`. Untuk setiap nama pembina, cari staf berdasarkan nama. Jika tidak ada, buat staf minimal berjabatan `Guru Mata Pelajaran`. Lalu isi `obj.pembina`.
- `_seed_struktur` memakai `get_or_create(guru=guru)` dan hanya mengatur `induk` serta `aktif`. Node dilewati bila staf tidak ditemukan. Jangan menulis field lama.
- `seed_struktur_dummy._ensure_node` memakai `guru` sebagai kunci. Root dicari lewat `guru__jabatan__iexact="Kepala Sekolah"`. Waka Kurikulum dicari lewat relasi `guru__jabatan`. Setiap Kaprodi yang dipastikan ada, baik staf baru maupun lama, mengisi `jurusan.kaprodi`.
- `import_datalama._import_program_keahlian` tidak mengisi `kaprodi_foto`. `_import_kepala_sekolah` membuat `StrukturSekolah(guru=staff, induk=None, aktif=True)` tanpa `nama`, `jabatan`, atau `foto`. `DELETE_ORDER` tetap menghapus `StrukturSekolah` sebelum `StaffDanGuru`.

- [ ] **Step 1: Tulis test yang gagal**

Perbarui `otak_aplikasi/test_import_datalama.py`:

```python
self.assertIsNone(struktur.induk)
self.assertTrue(struktur.aktif)
self.assertEqual(struktur.guru, kepala)
self.assertEqual(struktur.nama_tampil, "Kepala Sekolah Uji")
self.assertEqual(struktur.jabatan_tampil, "Kepala Sekolah")
```

Tambahkan test:

- Import program keahlian tidak gagal dan tidak menulis field `kaprodi_foto`.
- `seed_dummy` mengisi `Jurusan.kaprodi`, `ektra.pembina`, dan `StrukturSekolah.guru` tanpa error.
- `seed_dummy` mengisi email staf dari data seed hanya bila email kosong.
- `seed_dummy` idempoten saat dijalankan dua kali.
- `seed_struktur_dummy` mengisi `Jurusan.kaprodi` untuk staf baru dan staf lama.
- `seed_struktur_dummy` idempoten saat dijalankan dua kali.

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_import_datalama otak_aplikasi.test_features_datalama`

Expected: FAIL karena import masih menulis field lama dan seed masih memakai field lama.

- [ ] **Step 3: Perbarui tiga command**

Ubah seed dan import sesuai Interfaces. Hapus semua penulisan `kaprodi_nama`, `kaprodi_email`, `kaprodi_foto`, `StrukturSekolah.nama`, `StrukturSekolah.jabatan`, dan `StrukturSekolah.foto`. Ganti pencarian node berdasarkan teks `jabatan` dengan relasi `guru`.

- [ ] **Step 4: Jalankan test dan perintah pada database test**

Run: `env/bin/python manage.py test otak_aplikasi.test_import_datalama otak_aplikasi.test_features_datalama`

Run: `env/bin/python manage.py seed_dummy` dan `env/bin/python manage.py seed_struktur_dummy` hanya pada database development atau salinan database. Jangan jalankan pada database produksi.

Expected: test lulus dan command selesai tanpa error.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/management/commands/seed_dummy.py otak_aplikasi/management/commands/seed_struktur_dummy.py otak_aplikasi/management/commands/import_datalama.py otak_aplikasi/test_import_datalama.py otak_aplikasi/test_features_datalama.py
git commit -m "refactor: sesuaikan seed dan import dengan data personel dan kontak baru"
```

---

### Task 6: Verifikasi Menyeluruh dan Migrasi Database

**Files:**
- Tidak ada file baru.

- [ ] **Step 1: Jalankan pemeriksaan Django**

```bash
env/bin/python manage.py check
env/bin/python manage.py makemigrations --check --dry-run
```

Expected: `System check identified no issues` dan `No changes detected`.

- [ ] **Step 2: Jalankan seluruh test aplikasi**

```bash
env/bin/python manage.py test otak_aplikasi
```

Expected: semua test lulus. Perbaiki kegagalan yang terkait perubahan. Jangan mengubah perilaku di luar spec.

- [ ] **Step 3: Backup database development**

Ikuti prosedur backup tim. Jangan jalankan migrasi pada database tanpa backup.

- [ ] **Step 4: Jalankan migrasi pada salinan database atau database development**

```bash
env/bin/python manage.py migrate
```

Periksa hasil dengan Django shell:

- Enam `Jurusan` memiliki `kaprodi` dari staf yang benar.
- Semua node `StrukturSekolah` memiliki `guru` dan tidak ada duplikat guru.
- `KontakSosial` tinggal baris berposisi valid. Baris `mailto:` dan `tel:` sudah terhapus.
- `IdentitasSekolah` tetap berisi telepon dan email lama.
- Database baru tanpa data kontak tidak mendapat baris `IdentitasSekolah` kosong dari `0041`.

- [ ] **Step 5: Uji manual admin dan halaman**

Pastikan:

- Form `Jurusan` memakai autocomplete Kaprodi dan tidak menampilkan field lama.
- Form `ektra` memakai autocomplete pembina.
- Form `KontakSosial` menolak `mailto:` dan `tel:`.
- Form `StaffDanGuru` memiliki field `email`.
- `StrukturSekolah` tidak terdaftar di admin.
- Detail jurusan menampilkan Kaprodi atau `Belum ditentukan`.
- Daftar dan detail ekstrakurikuler menampilkan pembina atau `Belum ditentukan`.
- Halaman struktur menampilkan unit Kaprodi dari `Jurusan.kaprodi`, angka Program Keahlian sama dengan jumlah unit, dan setiap kartu bisa membuka modal.
- Beranda menampilkan enam posisi kontak: empat kanal `KontakSosial` ditambah Telepon dan Email.
- Navbar dan footer mengikuti kanal aktif.
- Halaman kontak menampilkan telepon, email, dan alamat dari `IdentitasSekolah`, tanpa jam operasional dan tanpa fallback hardcode.
- Formulir kontak memakai `RECIPIENT_ADDRESS`, lalu `IdentitasSekolah.email`.
- Hapus staf lewat admin berhasil dan node anak dipindahkan ke root.
- Chatbot Radja membaca Kaprodi, pembina, dan kontak dari sumber baru.

- [ ] **Step 6: Periksa status Git**

```bash
git status --short
```

Expected: tidak ada file pekerjaan yang belum di-commit. `.serena/` tetap tidak di-commit.
