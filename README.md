# Portal Web SMK Nurul Jadid

> **Membangun Masa Depan dengan Teknologi** — portal resmi SMK Nurul Jadid, Paiton, Probolinggo.
> Profil sekolah, program keahlian, berita, pengumuman, ekstrakurikuler, fasilitas, kontak, dan
> asisten informasi **Radja** dalam satu situs yang terkelola penuh melalui Django Admin.

[![Django](https://img.shields.io/badge/Django-4.2.30_LTS-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.x-4479A1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.x-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Waitress](https://img.shields.io/badge/Waitress-WSGI-2E8B57)](https://docs.pylonsproject.org/projects/waitress/)
[![Gemini](https://img.shields.io/badge/Radja-Gemini_3.5_Flash_Lite-4285F4?logo=google&logoColor=white)](#chatbot-tanya-radja)
[![Tests](https://img.shields.io/badge/tests-230_passing-2E7D32)](#pengujian)
[![Lisensi](https://img.shields.io/badge/lisensi-proprietary-475569)](#lisensi)

Portal resmi **SMK Nurul Jadid, Paiton, Probolinggo**. Aplikasi Django 4.2 LTS dengan MySQL untuk
menyajikan profil sekolah, program keahlian, berita, pengumuman, ekstrakurikuler, fasilitas,
informasi kontak, dan chatbot **Tanya Radja** berbasis Gemini. Seluruh konten dikelola melalui
Django Admin bertema Jazzmin.

Antarmuka publik memakai Tailwind CSS melalui CDN dan Material Symbols. Halaman detail, daftar,
pencarian, formulir kontak, dan widget Radja dirender di sisi server tanpa build step frontend.

> **Info cepat:** butuh panduan fitur? Lihat [Daftar Dokumentasi](#dokumentasi) atau langsung ke
> [Chatbot Tanya Radja](#chatbot-tanya-radja).

---

## Daftar Isi

- [Pratinjau](#pratinjau)
- [Fitur](#fitur)
- [Teknologi](#teknologi)
- [Struktur Proyek](#struktur-proyek)
- [Dokumentasi](#dokumentasi)
- [Persyaratan](#persyaratan)
- [Instalasi Lokal](#instalasi-lokal)
- [Variabel Lingkungan](#variabel-lingkungan)
- [Chatbot Tanya Radja](#chatbot-tanya-radja)
- [Halaman dan Contoh](#halaman-dan-contoh)
- [Model Data](#model-data)
- [Perintah Penting](#perintah-penting)
- [Pengujian](#pengujian)
- [Keamanan](#keamanan)
- [Produksi](#produksi)
- [Kontribusi](#kontribusi)
- [Lisensi](#lisensi)

---

## Pratinjau

**Beranda**

[![Beranda](docs/screenshots/home.jpeg)](docs/screenshots/home.jpeg)

| Berita | Program Keahlian |
| --- | --- |
| [![Berita](docs/screenshots/berita.jpeg)](docs/screenshots/berita.jpeg) | [![Program Keahlian](docs/screenshots/program-studi.jpeg)](docs/screenshots/program-studi.jpeg) |

| Profil Sekolah | Chatbot Tanya Radja |
| --- | --- |
| [![Profil Sekolah](docs/screenshots/profil-sekolah.jpeg)](docs/screenshots/profil-sekolah.jpeg) | [![Chatbot Tanya Radja](docs/screenshots/radja-chat.png)](docs/screenshots/radja-chat.png) |

**Tampilan ponsel**

<img src="docs/screenshots/mobile-home.jpeg" alt="Beranda pada ponsel" width="320">

---

## Fitur

**Halaman publik**

- Beranda: hero, statistik sekolah, sorotan berita, pengumuman penting, dan katalog jurusan.
- Profil sekolah: sejarah, visi, misi, fasilitas, serta data guru dan tenaga kependidikan.
- Program keahlian: daftar jurusan dan detail berisi kompetensi, fasilitas, prospek karier,
  sertifikasi, mitra industri, dan testimoni alumni.
- Berita: kategori, pencarian, paginasi 7 item, dan halaman detail dengan berita terkait.
  Detail berita menampilkan identitas tim redaksi (logo dan nama) secara dinamis, bagian
  **"Dikerjakan oleh"** berisi kartu dekoratif anggota aktif (foto, nama, job) yang mengerjakan,
  dan modal foto/nama/job/tim/kontak/deskripsi saat kartu anggota ditekan. Berita lama tanpa tim tetap
  memakai label statis Redaksi SMK Nurul Jadid.
- Pengumuman: penanda penting, kategori, pencarian, paginasi 6 item, statistik unduhan, dan
  lampiran dengan token unduhan UUID.
- Ekstrakurikuler: pemisahan wajib/pilihan, jadwal, pembina, prestasi, dan paginasi 8 item.
- Pencarian global lintas berita, pengumuman, jurusan, dan ekstrakurikuler.
- Kontak: formulir tervalidasi, peta lokasi, dan pengiriman email.

**Chatbot Tanya Radja**

- Widget chat **Tanya Radja** berlabel *Asisten Informasi SMK Nurul Jadid*, ringkas di ponsel dan
  desktop, lengkap dengan saran pertanyaan, riwayat sesi di `sessionStorage` (maks. 12 pesan), dan
  tombol bersihkan percakapan.
- Jawaban hanya bersumber dari data sekolah di database, dengan format Markdown aman: tebal,
  miring, kode, daftar, dan tautan sumber yang dapat diklik.
- FAQ cache di database: pertanyaan yang sama setelah normalisasi disimpan, dan setelah ditanya
  3 kali jawaban berikutnya dilayani tanpa memanggil Gemini sampai kedaluwarsa 7 hari.
- Izin riset opsional: pengguna dapat mencentang izin penyimpanan percakapan untuk riset kebutuhan
  pengguna (tanpa nama, IP, atau identitas akun); log hanya disimpan bila izin diberikan.
- Dapat dikelola lewat menu admin **FAQ Radja** dan **Log Riset Radja**: lihat pertanyaan
  tersering, sunting jawaban FAQ, baca log riset, atau hapus data.

**Panel admin**

- Manajemen seluruh konten melalui Django Admin.
- Tema Jazzmin dengan CSS kustom, sidebar berkategori, dan tab berbasis hash.
- Kompresi otomatis gambar unggahan melalui `ImageCompressedModel`.
- Editor teks kaya CKEditor 5 dengan sanitasi HTML allowlist (`nh3`).
- Paginasi, filter, dan pencarian pada daftar berita serta pengumuman.
- Manajemen FAQ Radja beserta penghitung `ask_count` dan `hit_count`, serta **Log Riset Radja**
  yang bersifat read-only.
- Manajemen **Anggota Tim Redaksi** terpisah (foto, nama, job/peran, deskripsi, kontak seperti
  WhatsApp/Instagram/GitHub, status aktif). Urutan anggota diatur dengan drag-and-drop pada daftar
  admin; input angka `urutan` tidak tampil di form. **Layanan** juga memakai drag-and-drop di daftar
  admin. Form **Tim Redaksi** memilih anggota yang sudah dibuat (logo tim transparan). Form Berita
  cukup memilih `tim_redaksi`; anggota aktif tim tersebut otomatis ditampilkan pada halaman detail
  berita.
- Dashboard analitik realtime dengan grafik **Pencarian AI Terpopuler (Top 5)** dari pertanyaan
  Radja yang paling sering dicari.

---

## Teknologi

| Lapisan | Teknologi |
| --- | --- |
| Bahasa | Python 3.10–3.12 |
| Framework | Django 4.2.30 LTS |
| Database | MySQL 8.x / MariaDB 10.6+ (`PyMySQL`) |
| Frontend | HTML5, Tailwind CSS (CDN), Material Symbols, JavaScript vanilla |
| Panel admin | django-jazzmin 3.0 |
| Editor | django-ckeditor-5 0.2.20 |
| Sanitasi HTML | nh3 0.3.8 |
| Gambar | Pillow 11.3, django-cleanup 8.1 |
| Chatbot | Google Gemini REST (`urllib`, tanpa dependency tambahan) |
| Server produksi | Waitress 3.0 + WhiteNoise 6.9 |
| Zona waktu | `Asia/Jakarta`, locale `id-id` |

Catatan: `django-ckeditor` 6.7.1 tetap ada di `requirements.txt` hanya karena migrasi historis
`0001_initial` mengimpor `ckeditor.fields`. Paket ini tidak masuk `INSTALLED_APPS`, tidak punya
route, dan tidak dipakai runtime.

---

## Struktur Proyek

```
website-smknj/
├── otak_aplikasi/              # Aplikasi utama
│   ├── management/commands/    # Perintah seed_dummy
│   ├── migrations/
│   ├── templatetags/           # Filter rich_text (sanitasi nh3)
│   ├── templates/              # Template halaman publik
│   ├── admin.py                # Konfigurasi Django Admin
│   ├── middleware.py           # Rate limit POST
│   ├── models.py               # Model konten + RadjaFaq + RadjaChatLog
│   ├── radja.py                # Konteks sekolah, Gemini, FAQ cache, log riset
│   ├── tests.py                # Suite regresi
│   ├── urls.py
│   └── views.py
├── web_smknj/                  # Konfigurasi proyek
│   ├── settings.py             # Pengembangan
│   ├── production_settings.py  # Produksi (berbasis env)
│   ├── storage.py              # Storage upload CKEditor 5
│   ├── context_processors.py
│   └── urls.py
├── static/                     # Aset sumber (CSS, JS, logo)
│   ├── css/radja-chat.css      # Gaya widget Radja
│   └── js/radja-chat.js        # Renderer Markdown aman + riwayat chat
├── docs/                       # Dokumentasi dan screenshot
│   ├── README.md               # Peta dokumentasi
│   ├── pages.md                # Panduan per halaman + contoh
│   ├── radja.md                # Panduan lengkap chatbot Radja
│   └── screenshots/
├── DESIGN.md                   # Token dan aturan desain
├── media/                      # Unggahan pengguna (runtime, tidak dilacak)
├── deploy.bat                  # Skrip server produksi (Windows)
├── deploy.env.example          # Contoh konfigurasi produksi
├── passenger_wsgi.py           # Entry point cPanel Python App
├── manage.py
└── requirements.txt
```

---

## Dokumentasi

| Dokumen | Isi |
| --- | --- |
| [`docs/README.md`](docs/README.md) | Peta dokumentasi dan panduan membaca |
| [`docs/pages.md`](docs/pages.md) | Route, parameter, sumber data, contoh respons per halaman |
| [`docs/radja.md`](docs/radja.md) | Arsitektur, FAQ cache, API, admin, dan troubleshooting Radja |
| [`DESIGN.md`](DESIGN.md) | Token warna, tipografi, komponen, dan aturan desain |
| [`docs/screenshots/`](docs/screenshots/) | Tangkapan layar untuk pratinjau |

---

## Persyaratan

- Python 3.10–3.12
- MySQL 8.x atau MariaDB 10.6+
- Virtual environment (disarankan)

---

## Instalasi Lokal

1. **Clone repositori**

   ```bash
   git clone https://github.com/areybra/website-smknj.git
   cd website-smknj
   ```

2. **Buat dan aktifkan virtual environment**

   ```bash
   python -m venv env
   ```

   Windows:

   ```bat
   env\Scripts\activate
   ```

   Linux/macOS:

   ```bash
   source env/bin/activate
   ```

3. **Instal dependensi**

   ```bash
   pip install -r requirements.txt
   ```

4. **Siapkan database**

   ```sql
   CREATE DATABASE smknj CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

5. **Simpan kredensial lokal**

   Rahasia tidak disimpan di repositori. Buat `web_smknj/local_settings.py` (gitignored):

   ```python
   SECRET_KEY = 'ganti-dengan-kunci-acak'

   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.mysql',
           'NAME': 'smknj',
           'USER': 'root',
           'PASSWORD': 'password-anda',
           'HOST': 'localhost',
           'PORT': '3306',
       }
   }
   ```

   File ini dimuat otomatis di akhir `settings.py`. Alternatifnya, isi variabel lingkungan
   `DJANGO_*` pada tabel di bawah. `SECRET_KEY` kosong membuat startup gagal dengan pesan jelas.
   Untuk mengaktifkan chatbot saat pengembangan, tambahkan juga `GEMINI_API_KEY = '...'` di file
   yang sama (jangan pernah di-commit).

6. **Migrasi dan superuser**

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

7. **(Opsional) Isi data contoh**

   ```bash
   python manage.py seed_dummy
   ```

8. **Jalankan server pengembangan**

   ```bash
   python manage.py runserver
   ```

   Situs: `http://127.0.0.1:8000/`  
   Admin: `http://127.0.0.1:8000/admin/`

---

## Variabel Lingkungan

Dipakai oleh `production_settings.py` dan `deploy.bat`. Untuk pengembangan, nilai yang sama dapat
diisi melalui `web_smknj/local_settings.py`.

| Variabel | Wajib | Keterangan |
| --- | --- | --- |
| `DJANGO_SETTINGS_MODULE` | Ya | `web_smknj.settings` (dev) atau `web_smknj.production_settings` (produksi) |
| `DJANGO_SECRET_KEY` | Produksi | Kunci rahasia Django minimal 50 karakter; startup gagal bila kosong/terlalu pendek |
| `DJANGO_ALLOWED_HOSTS` | Produksi | Daftar host dipisah koma |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Produksi | Origin CSRF dipisah koma, termasuk skema (`https://...`) |
| `DJANGO_DB_NAME` | Ya | Nama database, default `smknj` |
| `DJANGO_DB_USER` | Ya | Pengguna database, default `areybra` |
| `DJANGO_DB_PASSWORD` | Ya | Kata sandi database |
| `DJANGO_DB_HOST` | Tidak | Default `127.0.0.1` |
| `DJANGO_DB_PORT` | Tidak | Default `3306` |
| `DJANGO_HTTPS` | Tidak | `1` (default) mengaktifkan redirect SSL, cookie secure, dan HSTS. Set `0` hanya untuk staging HTTP lokal |
| `DJANGO_BEHIND_TLS_PROXY` | Tidak | `1` bila TLS diakhiri reverse proxy. Jangan diset bila port `8000` terekspos langsung |
| `DJANGO_SESSION_COOKIE_AGE` | Tidak | Umur sesi dalam detik, default `43200` (12 jam) |
| `DJANGO_BIND_HOST` | Tidak | Alamat bind Waitress untuk `deploy.bat`, default `0.0.0.0` |
| `DJANGO_BIND_PORT` | Tidak | Port Waitress untuk `deploy.bat`, default `8000` |
| `DJANGO_STATICFILES_BACKEND` | Tidak | Default `django.contrib.staticfiles.storage.StaticFilesStorage` (aman untuk shared hosting). Isi `whitenoise.storage.CompressedStaticFilesStorage` bila hosting mengizinkan banyak thread |
| `GEMINI_API_KEY` | Fitur Radja | API key Gemini untuk chatbot Tanya Radja. Isi hanya di environment server; jangan ditulis di template, JavaScript, atau commit ke git |
| `GEMINI_MODEL` | Tidak | Model Gemini untuk Radja, default `gemini-3.5-flash-lite` |
| `RADJA_FAQ_MIN_ASK_COUNT` | Tidak | Jumlah pertanyaan yang sama sebelum jawaban disimpan sebagai FAQ cache, default `3` |
| `RADJA_FAQ_TTL_DAYS` | Tidak | Umur jawaban FAQ cache sebelum diambil ulang dari Gemini, default `7` hari |

Contoh isian tersedia di `deploy.env.example`. `local_settings.py` hanya dimuat pada settings
pengembangan; settings produksi tidak pernah mewarisinya.

---

## Chatbot Tanya Radja

> **Ringkasan:** Radja adalah **Asisten Informasi SMK Nurul Jadid** yang menjawab hanya berdasarkan
> data di database, memakai Gemini di balik proxy server, merender Markdown dengan aman, menyimpan
> pertanyaan yang sering muncul sebagai FAQ agar tidak selalu memanggil AI, dan menyediakan izin
> penyimpanan log riset untuk kebutuhan pengguna.

| Komponen | Lokasi | Peran |
| --- | --- | --- |
| Widget & riwayat | `otak_aplikasi/templates/partials/_radja_chat.html`, `static/js/radja-chat.js`, `static/css/radja-chat.css` | Panel chat ringkas, checkbox izin riset, riwayat `sessionStorage` (maks. 12 pesan), renderer Markdown aman berbasis DOM |
| Proxy API | `radja_chat` di `otak_aplikasi/views.py` → `/api/radja/` | Validasi JSON, CSRF, batas 500 karakter, rate limit 20 POST/10 menit per IP, pencatatan log hanya bila `consent=true` |
| Konteks & Gemini | `otak_aplikasi/radja.py` | Menyusun konteks dari database sekolah, memanggil Gemini REST via `urllib`, menyaring riwayat, menyimpan log riset |
| FAQ cache | Model `RadjaFaq` + migration `0031_radjafaq.py` | Menyimpan pertanyaan, jawaban, `ask_count`, `hit_count`, status cache/aktif |
| Log riset | Model `RadjaChatLog` + migration `0032_radjachatlog.py` | Menyimpan pertanyaan, jawaban, dan waktu hanya dari pengguna yang memberi izin; tanpa IP/identitas |
| Panel admin | `RadjaFaqAdmin`, `RadjaChatLogAdmin` di `otak_aplikasi/admin.py` | Kelola FAQ; baca/hapus log riset (read-only) |

```mermaid
flowchart LR
    A[Pengguna] -->|POST /api/radja/ + CSRF| B[radja_chat]
    B --> C{FAQ cocok, aktif,<br/>belum kedaluwarsa?}
    C -->|Ya| D[RadjaFaq<br/>hit_count +1]
    D --> E[Balas jawaban tersimpan]
    C -->|Tidak| F[Konteks data sekolah<br/>+ riwayat + prompt]
    F --> G[Gemini REST API]
    G --> H[Simpan / perbarui RadjaFaq<br/>ask_count +1]
    H --> I[renderRichText aman di browser]
    E --> I
    I --> A
```

**Cara kerja FAQ cache**

1. Pertanyaan dinormalisasi (huruf kecil, tanda baca dibuang, spasi dirapikan) lalu di-hash
   SHA-256 menjadi `question_key`.
2. Pesan sangat pendek (<10 karakter atau <2 kata) tidak pernah masuk cache agar tidak mengotori
   data.
3. Setiap jawaban Gemini yang berhasil disimpan. Setelah `ask_count` mencapai
   `RADJA_FAQ_MIN_ASK_COUNT` (default **3**), entri ditandai `is_cached=True`.
4. Permintaan berikutnya dengan pertanyaan setara langsung dijawab dari database dan menaikkan
   `hit_count` tanpa memanggil Gemini.
5. Cache kedaluwarsa setelah `RADJA_FAQ_TTL_DAYS` (default **7**); permintaan berikutnya memanggil
   Gemini dan memperbarui jawaban. Entri dengan `is_active=False` tidak dilayani dari cache.
6. Kegagalan Gemini tidak membuat atau mengubah FAQ.

**Izin riset pengguna**

- Panel chat menampilkan checkbox **"Izinkan data percakapan disimpan untuk riset kebutuhan
  pengguna (tanpa nama, IP, atau identitas akun)"**. Default tidak dicentang.
- Pilihan disimpan di `localStorage` browser dan dikirim sebagai `consent: true/false` pada setiap
  request ke `/api/radja/`.
- Bila `consent=true`, pertanyaan dan jawaban disimpan ke `RadjaChatLog` dan dapat dibaca di admin
  **Log Riset Radja**. Tanpa izin, Radja tetap menjawab seperti biasa tetapi tidak membuat log
  riset. FAQ cache operasional tetap anonim dan tidak menyimpan identitas.
- Endpoint admin dashboard menampilkan grafik **Pencarian AI Terpopuler (Top 5)** berdasarkan total
  `ask_count + hit_count` pada `RadjaFaq`.

> **Deploy produksi:** jalankan `python manage.py migrate` agar tabel `RadjaFaq` dan
> `RadjaChatLog` tersedia, isi `GEMINI_API_KEY` di environment cPanel, lalu restart aplikasi
> (`touch tmp/restart.txt`). Pastikan server dapat mengakses HTTPS keluar ke
> `generativelanguage.googleapis.com`.

Panduan lengkap kontrak API, admin, keamanan, dan troubleshooting ada di
[`docs/radja.md`](docs/radja.md).

---

## Halaman dan Contoh

Ringkasan rute:

| Halaman | URL | Nama route |
| --- | --- | --- |
| Beranda | `/` | `home` |
| Profil sekolah | `/profil-sekolah/` | `profile` |
| Fasilitas | `/fasilitas/` | `facilities` |
| Berita | `/berita/` | `berita` |
| Detail berita | `/berita/<slug>/` | `news_detail` |
| Pengumuman | `/pengumuman/` | `announcements` |
| Detail pengumuman | `/pengumuman/<slug>/` | `announcements_detail` |
| Unduh lampiran | `/pengumuman/download/<uuid>/` | `download_pengumuman_file` |
| Ekstrakurikuler | `/ektrakurikuler/` | `extracurricular` |
| Detail ekstrakurikuler | `/ektrakurikuler/<slug>/` | `extracurricular_detail` |
| Program keahlian | `/program-studi/` | `program_studi` |
| Detail program keahlian | `/program-studi/<slug>/` | `program_studi_detail` |
| Kontak | `/kontak/` | `kontak` |
| Pencarian global | `/search/?q=<kata>` | `global_search` |
| Chatbot Radja | `POST /api/radja/` | `radja_chat` |
| Panel admin | `/admin/` | — |

Setiap halaman memiliki contoh URL, parameter, sumber data, dan contoh respons di
[`docs/pages.md`](docs/pages.md).

---

## Model Data

- `Jurusan` dengan `Kompetensi`, `FasilitasJurusan`, `ProspekKarir`, `Sertifikasi`,
  `MitraIndustri`, dan `TestimoniAlumni`
- `FasilitasLab` dan `PeralatanLab`
- `news` dan `newsCategory`; `news` dapat terhubung ke satu `TimRedaksi`
- `TimRedaksi` (nama, logo transparan, deskripsi, pilihan `anggota`) dan `AnggotaTimRedaksi`
  (nama, job/peran, foto, deskripsi, kontak, aktif); field internal `urutan` diatur lewat
  drag-and-drop di daftar admin
- `Pengumuman`, `categoryPengumuman`, dan `FilePengumuman`
- `ektra` dan `ektraCategory`
- `StaffDanGuru` dan `MataPelajaran`
- `SchoolStatistics`
- `RadjaFaq` — cache FAQ chatbot: pertanyaan, `question_key`, jawaban, `ask_count`, `hit_count`,
  `is_cached`, `is_active`, dan timestamp

`Kelas`, `GaleriFoto`, dan `StrukturSekolah` memakai urutan otomatis tanpa input urutan. `Kelas`
diurutkan menurut tingkat, nama, dan ID; `GaleriFoto` menurut halaman, `section`, dan ID;
`StrukturSekolah` menurut urutan kanonik jabatan. `FotoTalent` memakai field `section` eksplisit
yang dipilih admin.

Semua model bergambar mewarisi `ImageCompressedModel`, yang mengompresi unggahan saat `save()`.
Lampiran pengumuman memakai `download_token` UUID; ID numerik tidak lagi diekspos.

---

## Perintah Penting

| Kebutuhan | Perintah |
| --- | --- |
| Jalankan server pengembangan | `python manage.py runserver` |
| Terapkan migrasi database | `python manage.py migrate` |
| Buat admin pertama | `python manage.py createsuperuser` |
| Isi data contoh | `python manage.py seed_dummy` |
| Cek konfigurasi Django | `python manage.py check` |
| Cek perubahan model | `python manage.py makemigrations --check --dry-run` |
| Jalankan seluruh test | `python manage.py test otak_aplikasi` |
| Jalankan test Radja saja | `python manage.py test otak_aplikasi.test_radja` |
| Kumpulkan aset statis | `python manage.py collectstatic --noinput` |

---

## Pengujian

```bash
python manage.py test otak_aplikasi
```

Suite berisi **215 test**: impor data lama, seed lab, token unduhan lampiran, batas dan tipe
upload editor, rate limit login admin/formulir kontak/Radja, validasi kontak, paginasi, penolakan
path traversal media, cache key, sanitasi rich text, aset widget Radja, FAQ cache (normalisasi,
ambang 3×, hit, kedaluwarsa, entri nonaktif, pesan pendek, kegagalan Gemini), izin log riset Radja,
grafik Top 5 pencarian AI, dan smoke test seluruh halaman admin.

Pemeriksaan tambahan:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
node --check static/js/radja-chat.js
```

> **Tips:** setelah mengubah CSS/JS Radja, naikkan query versi (`?v=5` dan seterusnya) di template
> yang memuat `radja-chat.css`/`radja-chat.js`, lalu lakukan hard refresh browser.

---

## Keamanan

- Header `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, dan `Referrer-Policy:
  same-origin`.
- HTTPS, cookie secure, dan HSTS aktif secara default di produksi (`DJANGO_HTTPS=1`).
- Rate limit POST: login admin 5 permintaan/5 menit, formulir kontak 5 permintaan/10 menit, dan
  endpoint chatbot Radja 20 permintaan/10 menit per IP dan path. Memakai cache lokal per proses.
- `GEMINI_API_KEY` hanya dibaca di server dan tidak pernah dirender ke HTML/JavaScript.
- Endpoint Radja mewajibkan CSRF, membatasi pesan 500 karakter, dan memangkas riwayat menjadi
  maksimal 12 pesan; FAQ hanya menyimpan teks pertanyaan/jawaban tanpa IP atau identitas pengguna.
  Log riset `RadjaChatLog` hanya dibuat bila pengguna mengirim `consent=true` dan tidak menyimpan
  IP, ID pengguna, atau ID sesi.
- Jawaban Radja dirender lewat DOM API (`textContent`/elemen eksplisit, tanpa `innerHTML`); skema
  link berbahaya seperti `javascript:` ditolak, tautan eksternal memakai
  `rel="noopener noreferrer"`.
- Upload editor dibatasi 5 MB, hanya `jpg`, `jpeg`, `png`, `gif`, dan `webp`, khusus staf. Guard
  tambahan menolak gambar dekompresi bom dengan HTTP 400.
- Isi rich text disanitasi dengan allowlist `nh3` sebelum dirender.
- Lampiran pengumuman diunduh melalui token UUID dan `Content-Disposition` yang disanitasi.
- Sesi default 12 jam.
- `SECRET_KEY` wajib terisi; startup gagal bila kosong.

---

## Produksi

Produksi memakai Waitress dan WhiteNoise dengan `DEBUG=False`.

1. Salin contoh konfigurasi, lalu isi nilainya:

   ```bat
   copy deploy.env.example deploy.env
   ```

   ```env
   DJANGO_SECRET_KEY=...
   DJANGO_DB_NAME=smknj
   DJANGO_DB_USER=areybra
   DJANGO_DB_PASSWORD=...
   DJANGO_DB_HOST=127.0.0.1
   DJANGO_DB_PORT=3306
   DJANGO_ALLOWED_HOSTS=smknj.sekolah.sch.id
   DJANGO_CSRF_TRUSTED_ORIGINS=https://smknj.sekolah.sch.id
   ```

   `DJANGO_SECRET_KEY` minimal 50 karakter; buat dengan
   `python -c "import secrets; print(secrets.token_urlsafe(50))"`.
   `DJANGO_BIND_HOST`/`DJANGO_BIND_PORT` bisa diisi bila ingin mengganti alamat bind Waitress.
   Untuk chatbot, tambahkan `GEMINI_API_KEY=...`, `GEMINI_MODEL=gemini-3.5-flash-lite`, serta
   opsional `RADJA_FAQ_MIN_ASK_COUNT=3` dan `RADJA_FAQ_TTL_DAYS=7`.

2. Jalankan:

   ```bat
   deploy.bat
   ```

   Skrip memeriksa `deploy.env` dan virtualenv, menjalankan `migrate` (aman/no-op bila database sudah
   sinkron), `collectstatic`, lalu `waitress-serve` pada port `8000`.

3. Template di-cache saat `DEBUG=False`. Setelah mengubah template, hentikan proses pada port
   `8000` lalu jalankan ulang `deploy.bat`.

`web_smknj/wsgi.py` dan `web_smknj/asgi.py` memakai `web_smknj.production_settings` secara default
bila `DJANGO_SETTINGS_MODULE` tidak diset. Untuk cPanel **Setup Python App**, gunakan
`passenger_wsgi.py` di root proyek sebagai startup file dan isi environment variables dari
`deploy.env` di menu Python App.

### Di belakang reverse proxy TLS

Waitress hanya listen HTTP. TLS harus diakhiri nginx, Caddy, atau sejenisnya. Tambahkan
`DJANGO_BEHIND_TLS_PROXY=1` dan pastikan proxy **menimpa** header dari klien:

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto https;
}
```

Jangan set `DJANGO_BEHIND_TLS_PROXY=1` bila port `8000` terekspos langsung: klien bisa memalsukan
header. Staging HTTP lokal boleh memakai `DJANGO_HTTPS=0`; jangan dipakai di produksi.

### Impor database siap pakai lewat phpMyAdmin

Bila database Django sudah lengkap dan sudah menjalankan seluruh migrasi (seperti database
`smknj` lokal saat ini), impor bisa dilakukan langsung lewat phpMyAdmin tanpa `import_datalama`
atau `loaddata`:

1. Ekspor database lokal `smknj` lewat phpMyAdmin (**Export → SQL**), atau gunakan file
   `datalama/smknj_django.sql` yang sudah dihasilkan dari database tersebut. File ini berisi data
   siswa dan hash password admin, jadi jangan di-commit atau dibagikan.
2. Di server produksi, buat database kosong lewat phpMyAdmin, lalu **Import** file SQL tersebut.
3. Isi `deploy.env` dengan kredensial database produksi dan domain.
4. Pasang aplikasi dan dependensi:

   ```bat
   python -m venv env
   env\Scripts\activate
   pip install -r requirements.txt
   ```

5. Jalankan layanan:

   ```bat
   deploy.bat
   ```

   `migrate` tidak wajib karena skema dan tabel `django_migrations` sudah ikut terimpor. Bila ingin
   memastikan, jalankan `python manage.py migrate --noinput` sebelum `deploy.bat` (akan no-op bila
   sudah sinkron). Akun admin dari database lokal ikut terimpor; buat superuser baru bila perlu.
   Jangan lupa menyalin folder `media/` bila ada gambar/PDF yang diunggah.

### Migrasi data lama ke database Django produksi

Jangan arahkan `DATABASES` Django langsung ke skema database Laravel lama. Buat database baru
(kosong) untuk Django, jalankan migrasi, lalu impor isi database lama lewat dump SQL.

1. Backup database lama dan database Django produksi.
2. Buat database baru di MariaDB/MySQL, misalnya `smknj_django`:

   ```sql
   CREATE DATABASE smknj_django CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

3. Isi variabel `DJANGO_DB_*` di `deploy.env` agar menunjuk database baru tersebut, lalu jalankan:

   ```bash
   python manage.py migrate
   ```

4. Ekspor database lama dari server lama:

   ```bash
   mysqldump -u USER_LAMA -p --default-character-set=utf8mb4 \
     --no-tablespaces NAMA_DB_LAMA > datalama/smkf7622_new_website.sql
   ```

   Salin file dump ke server produksi (atau gunakan file dump yang sudah ada).

5. Validasi dulu tanpa menulis database, lalu impor:

   ```bash
   python manage.py import_datalama --dump datalama/smkf7622_new_website.sql --dry-run
   python manage.py import_datalama --dump datalama/smkf7622_new_website.sql
   ```

   Command ini mengganti isi tabel konten Django dengan data lama yang dipertahankan (berita,
   program keahlian, layanan, identitas sekolah, visi-misi, kata alumni, kepala sekolah, siswa).
   Data yang tidak dipakai lagi dibersihkan, `KontakSosial` dipertahankan, dan satu laboratorium
   beserta peralatannya dibuat untuk setiap jurusan. Gambar dan PDF sengaja dikosongkan; unggah
   lewat Admin.

6. Buat superuser, kumpulkan aset statis, lalu jalankan layanan:

   ```bash
   python manage.py createsuperuser
   python manage.py collectstatic --noinput
   deploy.bat
   ```

Setelah aplikasi baru berjalan dan diverifikasi, database lama boleh dijadikan arsip read-only
atau dihapus setelah backup. Jika database lama berada di server yang sama, cukup tidak memberinya
koneksi ke aplikasi Django; semua tabel lama bisa di-`DROP` terpisah setelah backup.

---

## Kontribusi

1. Fork repositori dan buat branch fitur: `git checkout -b feat/nama-fitur`.
2. Gunakan konvensi commit `type(scope): ringkasan`.
3. Pastikan `python manage.py check` bersih, test lulus, dan halaman terkait merespons `200`.
4. Ajukan pull request dengan deskripsi perubahan dan langkah verifikasi.

Jangan pernah meng-commit `web_smknj/local_settings.py`, `deploy.env`, isi `media/`, atau log
internal.

---

## Lisensi

Belum ada lisensi terbuka. Seluruh hak cipta konten dan kode dimiliki SMK Nurul Jadid.
Hubungi pihak sekolah untuk izin penggunaan ulang.

---

© 2026 SMK Nurul Jadid — Paiton, Probolinggo.
