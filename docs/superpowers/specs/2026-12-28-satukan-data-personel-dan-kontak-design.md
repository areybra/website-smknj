# Satukan Data Personel dan Kontak Sekolah

**Tanggal:** 2026-12-28

**Status:** Menunggu persetujuan

## Tujuan

- Data Kaprodi pada `Jurusan` dipilih dari data `Guru & Staff`.
- Data pembina pada `ektra` dipilih dari data `Guru & Staff`.
- `StrukturSekolah` hanya menunjuk data `Guru & Staff`. Bagan tidak menyimpan salinan nama, jabatan, atau foto.
- `IdentitasSekolah` menjadi sumber tunggal telepon, email, website, dan alamat sekolah.
- `KontakSosial` hanya menyimpan kanal media sosial, chat, dan tautan lain. Kanal telepon dan email dibentuk dari `IdentitasSekolah`.

## Kebutuhan

### Kaprodi Jurusan

- `Jurusan` memiliki relasi `kaprodi` ke `StaffDanGuru`. Relasi boleh kosong.
- Satu staf boleh menjadi Kaprodi untuk lebih dari satu jurusan.
- Admin `Jurusan` memilih Kaprodi lewat autocomplete dari data `Guru & Staff`.
- `StaffDanGuru` memiliki field `email` yang boleh kosong.
- Halaman detail jurusan menampilkan nama dan email Kaprodi dari data staf. Jika Kaprodi kosong, halaman menampilkan `Belum ditentukan`.
- Field lama `kaprodi_nama`, `kaprodi_email`, dan `kaprodi_foto` dihapus setelah data dipindahkan.

### Pembina ekstrakurikuler

- `ektra.pembina` adalah field teks (`CharField`) yang tersedia, bukan relasi ke `StaffDanGuru`. Relasi boleh kosong.
- Admin `ektra` mengisi pembina sebagai teks bebas tanpa autocomplete.
- Semua tampilan pembina menampilkan teks `pembina` langsung. Jika pembina kosong, tampilan memakai teks `Belum ditentukan`.
- Pembina diambil sebagai teks, tidak dari data `Guru & Staff`. Data pembina eksternal disimpan sebagai teks pada field `ektra.pembina`.
- Field teks `pembina` lama dikembalikan menjadi `CharField` tanpa kehilangan data.

### Struktur sekolah

- Setiap node `StrukturSekolah` wajib memiliki satu `guru`. Relasi bersifat satu-satu.
- Node tidak menyimpan `nama`, `jabatan`, atau `foto` sendiri.
- Nama, jabatan, dan foto node selalu dibaca dari `StaffDanGuru`.
- Sinkronisasi bagan tidak lagi mencocokkan node yatim berdasarkan teks jabatan.
- Admin `StrukturSekolah` tetap tidak didaftarkan.
- Hapus staf lewat admin tetap menghapus node dan memindahkan bawahannya ke root yang valid.
- Unit Kaprodi pada halaman struktur sekolah disusun dari `Jurusan.kaprodi`, bukan dari node berjabatan Kaprodi.

### Identitas dan kontak

- `IdentitasSekolah` menjadi sumber tunggal telepon, email, website, dan alamat.
- `IdentitasSekolah` menyediakan properti `alamat_lengkap`, `telepon_href`, dan `email_href`.
- `KontakSosial` hanya memakai empat posisi: `atas`, `kanan_atas`, `kanan_bawah`, dan `bawah`.
- `KontakSosial` menolak URL `mailto:` dan `tel:`. Pemeriksaan tidak membedakan huruf besar dan kecil.
- Beranda menampilkan kanal aktif dari `KontakSosial` ditambah Telepon dan Email dari `IdentitasSekolah` pada posisi `kiri_atas` dan `kiri_bawah`.
- Navbar, footer, halaman kontak, dan data chatbot membaca kanal aktif dari `KontakSosial` serta telepon dan email dari `IdentitasSekolah`.
- Footer dan halaman kontak tidak memakai fallback kontak hardcode.
- Blok `Jam Operasional` hardcode dihapus karena tidak memiliki sumber data.

## Non-Goals

- Temuan 3 (alumni), temuan 4 (fasilitas), dan temuan 6 (mitra industri) tidak diubah.
- Tidak membuat model pembina eksternal.
- Tidak mengubah hierarki `StrukturSekolah.induk`.
- Tidak menambah field koordinat atau alamat embed peta. Iframe peta di halaman kontak tetap.
- Tidak menambah field jam operasional.
- Tidak mengubah API atau format jawaban chatbot. Hanya sumber datanya yang berubah.
- Tidak mengubah data `Jurusan.kontak`, `Jurusan.gedung`, atau kontak khusus jurusan.

## Anti-Goals

- Jangan menyalin nama atau jabatan staf ke tabel lain.
- Jangan mempertahankan field teks lama sebagai cadangan.
- Jangan menghapus data lama sebelum dipindahkan ke relasi atau kolom baru.
- Jangan mengubah relasi M2M staf lama saat backfill Kaprodi.
- Jangan menambah dependensi atau aplikasi pihak ketiga.

## Batasan dan Data Aktual

- Aplikasi memakai Django 4.2 dan MySQL.
- Migrasi terakhir saat ini `0037_remove_urutan_fields.py`.
- `StrukturSekolah` mewarisi `ImageCompressedModel`. Pewarisan tetap diizinkan walau field gambar dihapus.
- Fungsi upload lama `struktur_upload_path` dan `jurusan_kaprodi_upload_path` tetap ada karena migrasi historis merujuknya.
- Data `Jurusan` aktual: enam baris dengan `kaprodi_nama`, `kaprodi_email`, dan `kaprodi_foto` kosong.
- Setiap jurusan memiliki staf terhubung lewat M2M dengan jabatan kanonik `Ketua Program Keahlian <kode>`.
- `ektra` kosong.
- Semua 15 node `StrukturSekolah` memiliki `guru_id`. Tidak ada node yatim atau duplikat per guru.
- Tidak ada `StrukturSekolah.foto` atau `Jurusan.kaprodi_foto` yang terisi.
- `IdentitasSekolah` id 1 berisi telepon `+62-822-6468-2385`, email `smknurja.paiton@gmail.com`, website `www.smknj.sch.id`, dan alamat lengkap.
- `KontakSosial` berisi enam baris: WhatsApp (`atas`), Instagram (`kanan_atas`), YouTube (`kanan_bawah`), Lokasi (`bawah`), Email (`mailto:`, `kiri_bawah`), dan Telepon (`tel:`, `kiri_atas`).
- Telepon `KontakSosial` (`+6281259075405`) berbeda dari telepon `IdentitasSekolah`. Migrasi mempertahankan nilai `IdentitasSekolah` yang sudah terisi.

## Pendekatan yang Dipilih

Gunakan relasi model dan satu sumber data. `Jurusan.kaprodi` dan `ektra.pembina` menjadi foreign key ke `StaffDanGuru`. `StrukturSekolah.guru` menjadi `OneToOneField` wajib. `IdentitasSekolah` menjadi sumber telepon dan email. `KontakSosial` hanya menyimpan kanal lain.

Perubahan dibagi menjadi empat migrasi berurutan:

1. `0038`: relasi Kaprodi `Jurusan` dan field `StaffDanGuru.email`.
2. `0039`: relasi pembina `ektra`.
3. `0040`: `StrukturSekolah` hanya memakai relasi `guru`.
4. `0041`: sumber tunggal kontak dan posisi `KontakSosial`.

Setiap migrasi menjalankan backfill atau pembersihan data sebelum menghapus kolom lama.

Alternatif yang ditolak:

1. Tetap memakai kolom teks: duplikasi data tetap ada dan sulit disinkronkan.
2. Memakai `GenericForeignKey`: relasi tidak dijaga database dan menambah kerumitan.
3. Memakai `ManyToManyField` untuk Kaprodi: satu jurusan bisa punya banyak Kaprodi tanpa aturan yang jelas.
4. Menambah model kontak baru: menambah lapisan data tanpa menghilangkan duplikasi.
5. Menghapus kolom lama lebih dulu: data lama bisa hilang jika backfill gagal.

## Rincian Teknis

### 1. Kaprodi Jurusan

- `StaffDanGuru.email = models.EmailField(blank=True, default='')`.
- `Jurusan.kaprodi = models.ForeignKey(StaffDanGuru, on_delete=models.SET_NULL, null=True, blank=True, related_name='jurusan_dipimpin')`.
- `StaffDanGuruAdmin` menampilkan `email` pada fieldset identitas. `search_fields` menambahkan `email`.
- `JurusanAdmin` mengganti fieldset `Kaprodi & Kontak` menjadi field `kaprodi`, `kontak`, dan `gedung`.
- `JurusanAdmin` memakai `autocomplete_fields = ("kaprodi",)`, `list_select_related = ("kaprodi",)`, dan `search_fields` memuat `kaprodi__nama`.
- Template `program/jurusan/detail_jurusan.html` memakai `jurusan.kaprodi.nama` dan `jurusan.kaprodi.email`. Inisial avatar memakai huruf pertama nama Kaprodi. Nilai kosong ditampilkan sebagai `Belum ditentukan`.
- Fieldset lama `kaprodi_nama`, `kaprodi_email`, dan `kaprodi_foto` dihapus dari model dan admin.

Urutan backfill migrasi `0038`:

1. Untuk setiap `Jurusan`, jika `kaprodi_nama` terisi:
   - Cari `StaffDanGuru` dengan `nama` sama tanpa membedakan huruf besar dan kecil. Pilih id terkecil bila ada beberapa.
   - Jika tidak ada, buat `StaffDanGuru` minimal dengan `nama`, `jabatan` `Ketua Program Keahlian <kode>`, `deskripsi` kosong, dan `pendidikan` kosong. Tambahkan jurusan ini ke M2M `jurusan` staf baru.
   - Isi `jurusan.kaprodi`.
   - Salin `kaprodi_email` ke `staff.email` hanya jika `staff.email` kosong.
   - Salin `kaprodi_foto` ke `staff.image` hanya jika `staff.image` kosong.
   - Jangan mengubah M2M staf yang sudah ada.
2. Jika `kaprodi_nama` kosong:
   - Cari staf yang terhubung ke jurusan lewat M2M `jurusan` dan memiliki jabatan kanonik `Ketua Program Keahlian <kode_jurusan>`. Pilih id terkecil.
   - Isi `jurusan.kaprodi` bila ditemukan. Jangan membuat staf baru.
3. Setelah semua jurusan diproses, hapus field `kaprodi_nama`, `kaprodi_email`, dan `kaprodi_foto`.

Migrasi memakai historical model dan helper normalisasi lokal. Migrasi tidak mengimpor kode model aplikasi.

### 2. Pembina ekstrakurikuler

- `ektra.pembina = models.CharField(max_length=200, blank=True, null=True)`.
- Tambah properti `ektra.pembina_nama`. Properti mengembalikan `self.pembina` jika ada, selain itu `Belum ditentukan`.
- `EktraAdmin` memakai `list_select_related = ("category",)`, `search_fields` memuat `pembina`, dan `autocomplete_fields = ("category",)`. Field `pembina` tetap ada di fieldset `Informasi`. `pembina` ditampilkan di `list_display`.
- View `ektrakurikuler` dan `detail_ektrakurikuler` memakai `select_related("category")` pada query utama dan query terkait.
- Template `index.html`, `program/ektrakurikuler/ektrakurikuler.html`, dan `program/ektrakurikuler/detail_ektrakurikuler.html` memakai `pembina_nama`. Teks `Belum ditentukan` selalu tampil bila `pembina` kosong.

Urutan migrasi `0039`:

1. Rename field teks `pembina` menjadi `pembina_lama`.
2. Tambah field `pembina` sebagai foreign key nullable.
3. Untuk setiap `ektra` dengan `pembina_lama` tidak kosong, isi `ektra.pembina` dengan staf yang ditemukan.
4. Hapus field `pembina_lama`.

Urutan migrasi `0042`:

1. Ubah field `pembina` dari foreign key ke `StaffDanGuru` menjadi `CharField(max_length=200, blank=True, null=True)`. Nilai staf yang terhubung dihapus (dikembalikan menjadi teks kosong atau nama staf tergantung data awal).

### 3. Struktur sekolah

- `StrukturSekolah.guru = models.OneToOneField(StaffDanGuru, on_delete=models.PROTECT, related_name='struktur_jabatan')`.
- `PROTECT` mencegah hapus staf menghapus node beserta bawahannya lewat `CASCADE` pada `induk`.
- Hapus field `nama`, `jabatan`, dan `foto`.
- Properti `nama_tampil`, `jabatan_tampil`, dan `foto_src` hanya membaca `self.guru`:
  - `nama_tampil` mengembalikan `self.guru.nama`.
  - `jabatan_tampil` mengembalikan `canonical_jabatan(self.guru.jabatan)`.
  - `foto_src` mengembalikan URL `self.guru.image` atau `None`.
- `__str__` memakai `jabatan_tampil` dan `nama_tampil`.

Urutan data migrasi `0040`:

1. untuk node dengan `guru_id` terisi, salin referensi `foto` ke `guru.image` bila `guru.image` kosong. Jangan menimpa foto yang sudah ada. Jangan menghapus file dari storage.
2. Untuk node duplikat per guru, simpan node dengan id terkecil. Pindahkan semua anak node duplikat ke node yang disimpan, lalu hapus node duplikat.
3. Untuk node tanpa guru, proses dari anak terdalam ke induk:
   - Tentukan leluhur valid pertama yang memiliki guru. Jika tidak ada, gunakan root (`None`).
   - Pindahkan anak langsung node ke leluhur valid tersebut.
   - Hapus node tanpa guru.
4. Ubah `guru` menjadi `OneToOneField` wajib dengan `on_delete=PROTECT`.
5. Hapus field `nama`, `jabatan`, dan `foto`.

Setelah migrasi, setiap node memiliki guru dan tidak ada dua node untuk guru yang sama.

Perubahan sinkronisasi di `otak_aplikasi/struktur.py`:

- `sync_struktur_sekolah` mencari node dengan `StrukturSekolah.objects.filter(guru=guru)`. Node baru dibuat dengan `guru` dan `aktif=True`. Fungsi tidak menulis `nama`, `jabatan`, atau `foto`.
- Pencocokan node yatim berdasarkan `jabatan` dihapus.
- Node milik staf non-struktural tetap dihapus seperti perilaku sekarang.
- `get_jabatan_choices` membaca `node.guru.jabatan`.
- `delete_struktur_for_guru` mencari root lewat `guru__jabatan__iexact=JABATAN_KEPALA_SEKOLAH`. Fungsi memindahkan anak ke root lalu menghapus node milik staf. Bila tidak ada node Kepala Sekolah lain, semua anak dipindahkan ke `induk=None` menjadi root. Tidak ada promosi otomatis. View memakai root pertama hasil urutan yang sekarang untuk `pimpinan_root`.
- `sort_struktur_nodes` dan `sync_struktur_sekolah_if_needed` tetap memakai properti node atau relasi `guru`.
- Tambah `StrukturSekolah` ke daftar receiver cache di `signals.py`.

Perubahan view `struktur_sekolah`:

- Ambil daftar `Jurusan` urut `id` dengan `select_related("kaprodi")` yang `kaprodi`-nya terisi.
- Ambil node aktif per guru dalam satu query.
- Untuk setiap jurusan ber-Kaprodi, buat node tampilan: node aktif milik guru Kaprodi jika ada, selain itu objek sementara `StrukturSekolah(guru=kaprodi)`.
- `kaprodi` pada context berisi daftar node tampilan urut `Jurusan.id`.
- `jurusan_units` berisi satu unit per jurusan ber-Kaprodi. Unit memuat `kaprodi` (node tampilan), `jurusan`, dan `mapel_groups`. `Jurusan` tanpa Kaprodi tidak membuat unit.
- `mapel_groups` tetap dibentuk dari guru non-struktural yang terhubung ke jurusan lewat M2M.
- `stats['program']` dihitung dari `len(jurusan_units)` agar angka Program Keahlian sama dengan unit yang tampil. `stats['total']` dan `stats['wakil']` tetap dihitung dari node aktif seperti sekarang.
- `pimpinan_root`, `waka_nodes`, `tata_usaha`, dan `tata_usaha_staff` tetap disusun dari pohon `induk`. Bila tidak ada root Kepala Sekolah, `pimpinan_root` tetap memakai `roots[0]` seperti perilaku sekarang.

Perubahan template:

- `profil/struktur_sekolah.html` memakai `unit.jurusan.nama` untuk judul unit.
- `profil/partials/_struktur_card.html` selalu merender tombol dan modal karena setiap node memiliki guru. Cabang tanpa guru dihapus.
- `profil/partials/_struktur_card_body.html` menghapus syarat `node.guru` untuk petunjuk profil.
- Properti node tetap tersedia untuk template.

### 4. Identitas dan kontak

Properti baru `IdentitasSekolah`:

- `alamat_lengkap`: gabungan `alamat`, `desa`, `kecamatan`, dan `kota` yang tidak kosong, dipisah `, `. Spasi berlebih dihapus.
- `telepon_href`: `tel:<nomer_telepon>` jika nomer telepon ada, selain itu string kosong.
- `email_href`: `mailto:<email>` jika email ada, selain itu string kosong.

Perubahan `KontakSosial`:

- Pilihan `Posisi` hanya `atas`, `kanan_atas`, `kanan_bawah`, dan `bawah`.
- `POSISI_CLASS` tetap memuat kelas untuk `kiri_atas` dan `kiri_bawah` dengan kunci string karena anggota enum untuk dua posisi itu dihapus. Item sintetis beranda memakai string `kiri_atas` dan `kiri_bawah`, bukan anggota enum.
- `clean()` menolak URL yang setelah `strip().lower()` diawali `mailto:` atau `tel:`. Pesan validasi menyarankan pengaturan lewat `IdentitasSekolah`.
- `help_text` field `url` menjelaskan bahwa kanal telepon dan email diatur di `IdentitasSekolah`.

Urutan migrasi `0041`:

1. Ambil baris `IdentitasSekolah` urut id pertama bila ada. Bila belum ada dan ada baris `KontakSosial` berawalan `mailto:` atau `tel:`, buat satu baris `IdentitasSekolah` kosong. Bila belum ada dan tidak ada baris yang perlu dipindahkan, biarkan tabel `IdentitasSekolah` kosong. Jangan menghapus baris `IdentitasSekolah` yang sudah ada.
2. Untuk setiap `KontakSosial` urut id yang URL-nya diawali `mailto:` atau `tel:` tanpa membedakan huruf besar dan kecil:
   - Untuk `mailto:`, isi `IdentitasSekolah.email` dari sisa URL bila kolom masih kosong.
   - Untuk `tel:`, isi `IdentitasSekolah.nomer_telepon` dari sisa URL bila kolom masih kosong.
   - Hapus baris `KontakSosial` tersebut.
3. Untuk baris tersisa dengan posisi `kiri_atas` atau `kiri_bawah`:
   - Pilih posisi yang belum terpakai dari urutan `atas`, `kanan_atas`, `kanan_bawah`, `bawah`.
   - Jika keempat posisi sudah terpakai, pilih posisi dengan jumlah baris paling sedikit. Urutan seri mengikuti urutan yang sama.
4. Ubah pilihan field `posisi` menjadi empat posisi baru.

Perubahan context processor:

- `web_smknj/context_processors.py` menambah `kontak_sosial_aktif` berisi `KontakSosial` aktif urut `id`.
- `global_navbar_data` tetap menyediakan `identitas_sekolah`.

Perubahan beranda:

- `views.beranda` membentuk `kontak_lingkaran`: kanal aktif `KontakSosial`, lalu item Telepon dengan posisi `kiri_atas` dan ikon `call` bila `identitas_sekolah.nomer_telepon` terisi, lalu item Email dengan posisi `kiri_bawah` dan ikon `mail` bila `identitas_sekolah.email` terisi.
- Item sintetis menyediakan atribut `nama`, `url`, `ikon`, dan `posisi_class`. `url` memakai `identitas_sekolah.telepon_href` dan `identitas_sekolah.email_href`. `posisi_class` diambil dari `KontakSosial.POSISI_CLASS` memakai string posisi.
- `index.html` mengiterasi `kontak_lingkaran` untuk lingkaran kontak.
- Preview ekstrakurikuler di `index.html` memakai `item.pembina_nama`.

Perubahan navbar dan footer:

- `layouts/navbar.html` dan `layouts/footer.html` mengganti tiga tautan hardcode dengan loop `kontak_sosial_aktif`. Ikon memakai `item.ikon`, label memakai `item.nama`, dan tautan memakai `item.url`.
- Tautan `http`/`https` membuka tab baru dengan `rel="noopener noreferrer"`.
- Blok ikon disembunyikan bila tidak ada kanal aktif.
- Footer menampilkan alamat, telepon, dan email dari `identitas_sekolah`. Baris kosong disembunyikan. Fallback hardcode dihapus.

Perubahan halaman kontak:

- View `kontak` menyiapkan context `tautan_lokasi`: kanal aktif pertama yang nama-nya `Lokasi` atau URL-nya memuat tautan Google Maps. Context ini dipakai pada semua jalur render: GET, error validasi POST, dan render akhir setelah POST.
- Hero dan panel informasi memakai telepon, email, dan `alamat_lengkap` dari `identitas_sekolah`. Baris telepon, email, dan alamat disembunyikan bila nilainya kosong.
- Tautan telepon memakai `telepon_href`. Tautan email memakai `email_href`.
- Alamat menjadi tautan ke `tautan_lokasi` bila tautan itu ada, selain itu teks biasa.
- Tombol `Lihat Lokasi` hanya tampil bila `tautan_lokasi` ada.
- Blok `Jam Operasional` dihapus.
- Bagian `Kanal Lain` menampilkan `kontak_sosial_aktif` (ikon, nama, tautan). Bagian disembunyikan bila kosong.
- Iframe peta tetap memakai URL embed yang sekarang.
- Tujuan email formulir memakai `settings.RECIPIENT_ADDRESS` bila terisi; bila kosong, memakai `identitas_sekolah.email`. Tidak ada fallback hardcode. Bila keduanya kosong, pengiriman dianggap gagal dan pesan error ditampilkan seperti kegagalan pengiriman email lain.

Perubahan chatbot `radja.py`:

- `_section_jurusan` memakai `select_related("kaprodi")` dan membaca `jurusan.kaprodi.nama` untuk field Kaprodi.
- `_section_ekstrakurikuler` memakai `select_related("category", "pembina")` dan `item.pembina_nama`.
- `_section_identitas` memakai `identitas.alamat_lengkap`.
- `_section_kontak` membaca telepon, email, website, dan `alamat_lengkap` dari `IdentitasSekolah`, lalu menampilkan kanal aktif dari `KontakSosial` urut id.
- `_section_struktur` tetap memakai properti node dan `select_related("guru")`.

Perubahan seed dan import:

- `seed_dummy`: urutan seed menjadi jurusan → berita → pengumuman → staff → ektra → struktur.
- `_seed_jurusan` tidak lagi menulis field Kaprodi lama. Setelah `_seed_staff`, helper Kaprodi mencari staf berdasarkan nama. Jika belum ada, helper membuat staf minimal berjabatan `Ketua Program Keahlian <kode>` dan menautkan jurusan. Helper menyalin email jurusan dari data seed ke `StaffDanGuru.email` hanya bila email staf masih kosong. Lalu helper mengisi `Jurusan.kaprodi`.
- `_seed_ektra` menyimpan nama pembina langsung sebagai teks pada `obj.pembina`, tanpa mencari atau membuat staf di `StaffDanGuru`.
- `_seed_struktur` memakai `get_or_create(guru=guru)` dan hanya mengatur `induk` serta `aktif`. Node dilewati bila staf tidak ditemukan.
- `seed_struktur_dummy`: `_ensure_node` memakai `guru` sebagai kunci. Root dicari lewat `guru__jabatan__iexact="Kepala Sekolah"`. Waka Kurikulum dicari lewat relasi `guru__jabatan`. Setiap Kaprodi yang dipastikan ada, baik staf baru maupun staf lama, mengisi `jurusan.kaprodi`.
- `import_datalama`: `_import_program_keahlian` tidak lagi mengisi `kaprodi_foto`. `_import_kepala_sekolah` membuat `StrukturSekolah(guru=staff, induk=None, aktif=True)` tanpa `nama`, `jabatan`, atau `foto`. `DELETE_ORDER` tetap menghapus `StrukturSekolah` sebelum `StaffDanGuru`.

## File Terdampak

- `otak_aplikasi/models.py`
- Migrasi baru:
  - `otak_aplikasi/migrations/0038_jurusan_kaprodi.py`
  - `otak_aplikasi/migrations/0039_ektra_pembina.py`
  - `otak_aplikasi/migrations/0040_struktur_guru.py`
  - `otak_aplikasi/migrations/0041_kontak_sumber_tunggal.py`
- `otak_aplikasi/admin.py`
- `otak_aplikasi/struktur.py`
- `otak_aplikasi/views.py`
- `otak_aplikasi/radja.py`
- `otak_aplikasi/signals.py`
- `web_smknj/context_processors.py`
- `otak_aplikasi/templates/index.html`
- `otak_aplikasi/templates/layouts/navbar.html`
- `otak_aplikasi/templates/layouts/footer.html`
- `otak_aplikasi/templates/kontak/kontak.html`
- `otak_aplikasi/templates/profil/struktur_sekolah.html`
- `otak_aplikasi/templates/profil/partials/_struktur_card.html`
- `otak_aplikasi/templates/profil/partials/_struktur_card_body.html`
- `otak_aplikasi/templates/program/jurusan/detail_jurusan.html`
- `otak_aplikasi/templates/program/ektrakurikuler/ektrakurikuler.html`
- `otak_aplikasi/templates/program/ektrakurikuler/detail_ektrakurikuler.html`
- `otak_aplikasi/management/commands/seed_dummy.py`
- `otak_aplikasi/management/commands/seed_struktur_dummy.py`
- `otak_aplikasi/management/commands/import_datalama.py`
- Test: `otak_aplikasi/tests.py`, `test_admin.py`, `test_radja.py`, `test_struktur_otomatis.py`, `test_data_cleanup.py`, `test_import_datalama.py`, `test_new_models.py`, `test_features_datalama.py`.

Test lama yang memakai field lama perlu disesuaikan. Test perilaku node tanpa guru dihapus karena node tanpa guru tidak lagi valid.

## Verifikasi

- Jalankan `env/bin/python manage.py check`.
- Jalankan `env/bin/python manage.py makemigrations --check --dry-run`.
- Jalankan `env/bin/python manage.py test otak_aplikasi`.
- Uji migrasi pada salinan database atau database development setelah backup:
  - Enam `Jurusan` memiliki `kaprodi` dari staf yang benar.
  - Semua node `StrukturSekolah` memiliki `guru` dan tidak ada duplikat guru.
  - `KontakSosial` tinggal empat baris posisi valid: WhatsApp, Instagram, YouTube, dan Lokasi.
  - `IdentitasSekolah` tetap berisi telepon dan email lama.
  - Baris `mailto:` dan `tel:` pada `KontakSosial` sudah terhapus.
  - Database baru tanpa data kontak tidak mendapat baris `IdentitasSekolah` kosong dari migrasi.
- Uji admin:
  - Form `Jurusan` memakai autocomplete Kaprodi dan tidak menampilkan field lama.
  - Form `ektra` memakai autocomplete pembina.
  - Form `KontakSosial` menolak `mailto:` dan `tel:`.
  - Form `StaffDanGuru` memiliki field `email`.
  - `StrukturSekolah` tetap tidak terdaftar di admin.
- Uji halaman:
  - Detail jurusan menampilkan Kaprodi atau `Belum ditentukan`.
  - Daftar dan detail ekstrakurikuler menampilkan pembina atau `Belum ditentukan`.
  - Halaman struktur sekolah menampilkan unit Kaprodi dari `Jurusan.kaprodi`, angka Program Keahlian sama dengan jumlah unit, dan kartu selalu bisa membuka modal.
  - Beranda menampilkan enam posisi kontak: empat kanal `KontakSosial` ditambah Telepon dan Email dari `IdentitasSekolah`.
  - Navbar dan footer mengikuti kanal aktif.
  - Halaman kontak menampilkan telepon, email, dan alamat dari `IdentitasSekolah`, tanpa jam operasional dan tanpa fallback hardcode.
  - Formulir kontak memakai `RECIPIENT_ADDRESS` bila terisi, lalu `IdentitasSekolah.email`, dan tidak memakai alamat hardcode.
  - Hapus staf lewat admin tidak gagal karena `PROTECT` dan node anak dipindahkan ke root.
  - Chatbot Radja membaca Kaprodi, pembina, dan kontak dari sumber baru.
- Uji perintah `seed_dummy`, `seed_struktur_dummy`, dan `import_datalama` pada database test.

## Hal yang Diserahkan ke Builder

- Nama fungsi helper di dalam migrasi dan cara memecah fungsi backfill.
- Nama helper context halaman kontak.
- Susunan test dan nama test baru.
- Apakah item sintetis kontak beranda memakai `SimpleNamespace`, dict, atau objek lain yang mendukung akses atribut template.
- Detail pesan validasi `KontakSosial.clean()` selama jelas dan menyebut `IdentitasSekolah`.
- Apakah `kontak_sosial` pada context beranda dipertahankan bersama `kontak_lingkaran` atau diganti.
