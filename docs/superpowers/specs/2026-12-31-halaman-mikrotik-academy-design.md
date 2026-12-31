# Halaman MikroTik Academy — Design Doc

Tanggal: 2026-12-31
Status: Draft untuk persetujuan

## Tujuan

Menambah halaman `/mikrotik-academy/` yang menjelaskan program MikroTik Academy SMK Nurul Jadid untuk siswa jurusan TKJ.

Halaman ini punya dua pembaca utama:

1. Orang tua yang menilai sekolah bersertifikasi.
2. Siswa TKJ yang ingin tahu alur belajar dan materi yang dipelajari.

## Fakta Program

Fakta yang dipakai di halaman hanya berasal dari pengguna:

- MikroTik Academy adalah program sekolah untuk siswa jurusan TKJ.
- Program bertujuan menambah pengetahuan jaringan siswa.
- Kegiatan dibimbing MikroTik Trainer.
- Bentuk kegiatannya pelatihan MTCNA.
- Peserta mendapat sertifikasi MTCNA.

Jangan menulis klaim yang belum terverifikasi, seperti kemitraan resmi "MikroTik Latvia", angka kelulusan, biaya, jadwal, atau kutipan kepala sekolah.

## Non-Goals

- Tidak ada formulir pendaftaran atau pembayaran.
- Teks halaman statis di template; tidak ada model admin untuk teks, roadmap, materi, atau FAQ.
- Hanya data trainer yang dikelola lewat model admin baru.
- Halaman Program Studi dan Ekstrakurikuler tidak diubah.

## Anti-Goals

- Jangan menampilkan nama trainer palsu. Saat belum ada trainer, tampilkan keadaan kosong.
- Jangan menampilkan trainer nonaktif.
- Jangan memecahkan redirect URL lama lain di `LegacyRedirectMiddleware`.

## Pendekatan

Tiga arah tata letak dipertimbangkan dan ditunjukkan lewat mockup:

- A — Akademik Terang: hero terang seperti halaman Program Studi, lalu fakta kunci, tentang program, MTCNA, roadmap, materi, trainer, FAQ, ajakan.
- B — Kampanye Biru: hero biru penuh dengan aksen emas seperti halaman Ekstrakurikuler.
- C — Panduan Dua Pembaca: tab "Untuk Orang Tua" dan "Untuk Siswa".

Pengguna memilih A. Alasan: paling dekat dengan halaman Program Studi yang sudah ada, tenang, resmi, dan mudah dirawat. Isi mengikuti halaman referensi MikroTik Academy SMK Prestasi Prima (penjelasan program, kartu keunggulan, 8 materi MTCNA), lalu ditambah roadmap belajar, trainer, dan FAQ.

## Keterangan Halaman

### Template

File: `otak_aplikasi/templates/program/mikrotik_academy.html`, extends `layouts/base.html`.

Urutan bagian:

1. Hero terang dengan latar `bg-page` dan pola blueprint.
   - Badge "MikroTik Academy · Jurusan TKJ".
   - Judul besar: "Belajar Jaringan, Raih Sertifikasi MTCNA".
   - Paragraf ringkas: program sekolah untuk siswa TKJ, dibimbing MikroTik Trainer, pelatihan MTCNA bersertifikat.
   - Tombol "Lihat Roadmap Belajar" (anchor ke `#roadmap`) dan "Hubungi Sekolah" (tautan ke halaman kontak).
   - Kartu fakta: "TKJ", "MikroTik Trainer", "Pelatihan MTCNA", "Sertifikat MTCNA".
2. Tentang Program: "Apa itu MikroTik Academy?" dengan paragraf, kotak "Untuk orang tua", dan 3 kartu: Sertifikasi MTCNA, Dibimbing Trainer, Praktik di Lab TKJ.
3. MTCNA: "Apa itu MTCNA?" — penjelasan MikroTik Certified Network Associate, sertifikasi kompetensi jaringan dari MikroTik, dan manfaat bagi siswa.
4. Roadmap Belajar (`id="roadmap"`): flowchart 4 tahap, tersambung tanda panah di desktop dan tersusun vertikal di layar kecil.
   1. Dasar Jaringan — konsep jaringan, model OSI/TCP-IP, IP addressing, subnetting.
   2. Pengenalan RouterOS — WebFig, WinBox, CLI, manajemen router, DHCP, bridging.
   3. Pendalaman MTCNA — routing, wireless, firewall dan NAT, QoS, tunnels/VPN.
   4. Ujian dan Sertifikasi — latihan soal, ujian MTCNA, sertifikat.
5. Materi MTCNA: 8 kartu bernomor 01–08:
   1. Introduction — WebFig, WinBox, dasar CLI MikroTik.
   2. DHCP — DHCP Client dan Server.
   3. Bridging — menghubungkan jaringan lokal dengan Bridge.
   4. Routing — static routing dan tabel routing.
   5. Wireless — keamanan jaringan nirkabel dan konfigurasi AP/Client.
   6. Firewall — NAT, Mangle, Filter Rules.
   7. QoS — Simple Queue dan PCQ.
   8. Tunnels — VPN dan PPTP.
6. Trainer: kartu dari model `TrainerMikroTik` aktif, urut `urutan` lalu `id`. Setiap kartu menampilkan foto (atau ikon pengganti), nama, badge sertifikasi, dan deskripsi. Jika kosong, tampilkan kotak putus-putus: "Belum ada data trainer."
7. Tanya Jawab: accordion `<details>` untuk orang tua. Pertanyaan:
   - Siapa yang dapat mengikuti program ini? → Siswa jurusan TKJ.
   - Apa itu sertifikasi MTCNA? → Penjelasan singkat.
   - Apa manfaat sertifikasi MTCNA? → Bekal kompetensi jaringan dan portofolio kerja.
   - Apakah trainer bersertifikasi? → Trainer program memiliki sertifikasi MikroTik.
   - Bagaimana cara mengikuti program ini? → Hubungi sekolah melalui halaman kontak.
8. Ajakan akhir: pita `bg-primary` berisi tombol "Hubungi Sekolah" dan "Lihat Program Studi".

Judul dan meta description memakai nama "MikroTik Academy - SMK Nurul Jadid". Gaya memakai token warna, font Inter, Material Symbols, dan pola yang sudah ada di `layouts/base.html`.

### Model Data

Model baru di `otak_aplikasi/models.py`:

`TrainerMikroTik(ImageCompressedModel)`:

| Field | Tipe | Keterangan |
|-------|------|------------|
| `nama` | `CharField(max_length=200)` | Wajib |
| `sertifikasi` | `CharField(max_length=200)` | Wajib, contoh "MTCNA", "MTCRE" |
| `deskripsi` | `TextField(blank=True, default='')` | Singkat |
| `image` | `ImageField(upload_to=trainer_upload_path, blank=True, null=True)` | Foto |
| `urutan` | `PositiveIntegerField(default=0)` | Urutan tampil |
| `aktif` | `BooleanField(default=True)` | Filter tampil |
| `created_at` | `DateTimeField(auto_now_add=True)` | |
| `updated_at` | `DateTimeField(auto_now=True)` | |

- `trainer_upload_path` memakai `_random_upload_name('trainer_mikrotik/', filename)`.
- `Meta.ordering = ('urutan', 'id')`, `verbose_name = 'Trainer MikroTik'`.
- `__str__` mengembalikan `nama`.

Migrasi baru dibuat dengan `makemigrations`.

### Admin

Daftarkan `TrainerMikroTik` di `otak_aplikasi/admin.py` dengan `AdminImagePreviewMixin`:

- `thumbnail_field = 'image'`.
- `list_display = ('thumbnail_preview', 'nama', 'sertifikasi', 'urutan', 'aktif')`.
- `list_filter = ('aktif',)`.
- `search_fields = ('nama', 'sertifikasi')`.
- `ordering = ('urutan', 'id')`.
- `TrainerMikroTik` masuk grup menu admin "Program & Akademik" di `otak_aplikasi/templatetags/admin_navigation.py` agar tidak muncul di grup "Lainnya".

### View dan URL

- `otak_aplikasi/views.py`: `mikrotik_academy(request)` mengambil `TrainerMikroTik.objects.filter(aktif=True).order_by('urutan', 'id')` lalu merender `program/mikrotik_academy.html` dengan konteks `trainers`.
- `otak_aplikasi/urls.py`: `path('mikrotik-academy/', views.mikrotik_academy, name='mikrotik_academy')`.
- `otak_aplikasi/middleware.py`: hapus `"/mikrotik-academy": "/program-studi/"` dari `EXACT_REDIRECTS`.
- `otak_aplikasi/test_legacy_redirects.py`: hapus kasus `/mikrotik-academy` dari daftar redirect dan tambah uji bahwa halaman baru memberi respons 200.

### Navigasi

Tambahkan tautan "MikroTik Academy" di dropdown Program pada `otak_aplikasi/templates/layouts/navbar.html`, versi desktop dan mobile, memakai ikon Material Symbols `hub`. Tautan tampil setelah "Semua Program Studi".

### Data Awal

Tidak menambah seed dummy untuk trainer. Halaman menampilkan keadaan kosong sampai admin mengisi data. Untuk pemeriksaan lokal, trainer dapat dibuat lewat panel admin atau shell.

## Pengujian

- Model: membuat trainer, urutan `urutan` lalu `id`, `__str__`.
- Halaman: GET `/mikrotik-academy/` memberi 200 dan memakai template yang benar; memuat bagian kunci (MikroTik Academy, MTCNA, Roadmap Belajar, Materi MTCNA, Tanya Jawab); menampilkan trainer aktif; tidak menampilkan trainer nonaktif; menampilkan pesan kosong saat tidak ada trainer; navbar memuat tautan halaman.
- Redirect: `/mikrotik-academy` tidak lagi redirect ke `/program-studi/`; `/mikrotik-academy/` memberi 200; redirect lama lain tetap.
- Admin: `TrainerMikroTik` terdaftar di admin.

## Verifikasi dan Migrasi

- Database pengembangan adalah MySQL `smknj` di `127.0.0.1:3306` dengan user `root` tanpa password, dimuat dari `web_smknj/local_settings.py` saat `DJANGO_SETTINGS_MODULE` tidak menunjuk `production_settings`. File `db.sqlite3` di repo tidak dipakai.
- Database produksi hanya aktif bila `DJANGO_SETTINGS_MODULE=web_smknj.production_settings`. Jangan jalankan perintah Django dengan pengaturan itu.
- Sebelum `migrate`, buat backup database `smknj` ke `/tmp/opencode/backup_smknj_<timestamp>.sql` memakai skrip Python `pymysql` di dalam `env/bin/python` karena `mysqldump` dan `mysql` tidak tersedia. Periksa file backup ada dan berisi sebelum migrasi.
- Jalankan `env/bin/python manage.py migrate` (pengaturan pengembangan).
- `manage.py check` dan `makemigrations --check --dry-run` bersih.
- Seluruh test `otak_aplikasi` lulus.

## Yang Diserahkan ke Builder

- Susunan detail kelas Tailwind, jarak, dan bentuk kartu mengikuti gaya halaman Program Studi.
- Teks paragraf dan FAQ boleh dirapikan selama tetap sesuai fakta program.
- Bentuk visual flowchart (garis, panah, nomor) bebas selama jelas dan responsif.
