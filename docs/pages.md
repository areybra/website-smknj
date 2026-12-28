# Panduan Halaman

> **Peta perilaku situs:** route, parameter, sumber data, cache, dan contoh respons seluruh
> halaman publik serta endpoint chatbot Radja.

[![Halaman](https://img.shields.io/badge/cakupan-halaman_publik_%2B_API-0047AB)](#)
[![Dokumentasi](https://img.shields.io/badge/kembali-pusat_dokumentasi-475569)](README.md)
[![Radja](https://img.shields.io/badge/detail_chatbot-docs%2Fradja.md-4285F4)](radja.md)

Dokumen ini menjelaskan setiap halaman publik, sumber datanya, parameter yang didukung, dan contoh
pemakaian. Contoh URL memakai data dari `python manage.py seed_dummy`; pada instalasi lain, ganti
slug dengan data yang ada di database.

Semua halaman publik merespons `200` tanpa login. Halaman detail menaikkan `view_count` satu kali
per permintaan.

| Halaman | Contoh URL |
| --- | --- |
| Beranda | `/` |
| Profil sekolah | `/profil-sekolah/` |
| Fasilitas | `/fasilitas/` |
| Berita | `/berita/?kategori=prestasi` |
| Detail berita | `/berita/akuntansi-raih-juara-2-lomba-cerdas-cermat-perpajakan/` |
| Pengumuman | `/pengumuman/?category=Akademik` |
| Detail pengumuman | `/pengumuman/jadwal-ujian-akhir-semester-ganjil/` |
| Unduh lampiran | `/pengumuman/download/<uuid>/` |
| Ekstrakurikuler | `/ektrakurikuler/?kategori=olahraga` |
| Detail ekstrakurikuler | `/ektrakurikuler/futsal/` |
| Program keahlian | `/program-studi/` |
| Detail program keahlian | `/program-studi/akuntansi/` |
| Kontak | `/kontak/` |
| Pencarian global | `/search/?q=prestasi` |
| Chatbot Radja (API) | `POST /api/radja/` |
| Panel admin | `/admin/login/` |

---

## Beranda

- **Route:** `home` (`/`)
- **Template:** `otak_aplikasi/templates/index.html`
- **Query:** tidak ada
- **Sumber data:** 5 pengumuman terbaru, 1 pengumuman penting, 3 berita terbaru, total berita,
  seluruh jurusan, `SchoolStatistics` aktif, dan kepala sekolah.
- **Cache:** `beranda_data`, 1 jam. Signal model menghapus cache saat data berubah.

Contoh:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/
```

```text
200
```

Contoh isi: hero sambutan kepala sekolah, kartu statistik (siswa, guru, jurusan, mitra), tiga berita
terbaru, pengumuman penting, dan grid program keahlian.

---

## Profil Sekolah

- **Route:** `profile` (`/profil-sekolah/`)
- **Template:** `otak_aplikasi/templates/profil/profil_sekolah.html`
- **Query:** tidak ada
- **Sumber data:** konten statis di template (sejarah, visi, misi, fasilitas, sambutan).
- **Catatan:** halaman ini tidak melakukan query database.

Contoh:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/profil-sekolah/
```

```text
200
```

---

## Fasilitas

- **Route:** `facilities` (`/fasilitas/`)
- **Template:** `otak_aplikasi/templates/profil/fasilitas.html`
- **Query:** `page` (default `1`)
- **Sumber data:** `FasilitasLab` beserta `PeralatanLab`, diurutkan `nama_lab`, `id`; 6 item per
  halaman.
- **Cache:** `fasilitas_<hash>`, 1 jam.

Contoh:

```bash
curl -s -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8000/fasilitas/?page=2"
```

```text
200
```

Contoh isi: kartu laboratorium dengan nama, jurusan, jumlah peralatan, dan daftar peralatan.

---

## Berita

- **Route:** `berita` (`/berita/`)
- **Template:** `otak_aplikasi/templates/berita/berita.html`
- **Query:**
  - `search` — cocokkan judul, isi, atau nama kategori.
  - `kategori` — slug kategori, misalnya `prestasi`.
  - `page` — default `1`, 7 berita per halaman.
- **Sumber data:** `news` dan `newsCategory`, terbaru lebih dulu.
- **Cache:** `berita_<hash>`, 1 jam.

Contoh:

```bash
curl -s "http://127.0.0.1:8000/berita/?kategori=prestasi&page=1" -o /dev/null -w "%{http_code}\n"
```

```text
200
```

Contoh kombinasi filter dan pencarian:

```text
/berita/?search=lks&kategori=prestasi
```

Item pertama halaman ditampilkan sebagai berita utama; sisanya sebagai kartu daftar.

---

## Detail Berita

- **Route:** `news_detail` (`/berita/<slug>/`)
- **Template:** `otak_aplikasi/templates/berita/detail_berita.html`
- **Parameter:** `slug` unik berita.
- **Sumber data:** berita utama, 3 berita terkait sekategori, 3 berita terbaru, 5 berita trending,
  berita sebelumnya, berita selanjutnya, serta `tim_redaksi` dan anggota aktif tim tersebut
  (`tim_redaksi.anggota` dengan `aktif=True`, urut `urutan`, `id`).
- **Redaksi:** bila berita memiliki `tim_redaksi`, header menampilkan logo dan nama tim; bila tidak,
  tampilan memakai fallback statis "Redaksi SMK Nurul Jadid" / "Berita Sekolah". Anggota aktif tampil
  sebagai kartu dekoratif (foto, nama, job) di bagian **"Dikerjakan oleh"** tanpa batas jumlah;
  klik kartu membuka modal berisi foto, nama, job, tim, kontak, dan deskripsi. Kontak yang
  diisi (misalnya WhatsApp, Instagram, atau GitHub) ditampilkan pada modal. Berita tanpa anggota aktif
  tetap menampilkan identitas tim tanpa bagian kosong.
- **Efek samping:** `view_count` bertambah 1.

Contoh:

```text
/berita/akuntansi-raih-juara-2-lomba-cerdas-cermat-perpajakan/
```

Isi rich text disanitasi dengan filter `rich_text` sebelum dirender. Slug yang tidak ada
menghasilkan `404`.

---

## Pengumuman

- **Route:** `announcements` (`/pengumuman/`)
- **Template:** `otak_aplikasi/templates/pengumuman/pengumuman.html`
- **Query:**
  - `search` — cocokkan judul, deskripsi, atau nama kategori.
  - `category` — nama kategori persis, misalnya `Akademik`.
  - `page` — default `1`, 6 pengumuman per halaman.
- **Sumber data:** `Pengumuman`, `categoryPengumuman`, `FilePengumuman`; total file, total unduhan,
  dan file paling banyak diunduh.
- **Cache:** `pengumuman_<hash>`, 1 jam.

Contoh:

```bash
curl -s "http://127.0.0.1:8000/pengumuman/?category=Akademik" -o /dev/null -w "%{http_code}\n"
```

```text
200
```

Pengumuman dengan `penting=True` tampil di blok prioritas.

---

## Detail Pengumuman

- **Route:** `announcements_detail` (`/pengumuman/<slug>/`)
- **Template:** `otak_aplikasi/templates/pengumuman/detail_pengumuman.html`
- **Sumber data:** pengumuman utama, 3 pengumuman terkait sekategori, pengumuman sebelumnya dan
  selanjutnya.
- **Efek samping:** `view_count` bertambah 1.

Contoh:

```text
/pengumuman/jadwal-ujian-akhir-semester-ganjil/
```

Lampiran dirender sebagai tombol unduh dengan token UUID, bukan ID numerik.

---

## Unduh Lampiran Pengumuman

- **Route:** `download_pengumuman_file` (`/pengumuman/download/<uuid>/`)
- **Parameter:** `uuid` dari `FilePengumuman.download_token`.
- **Perilaku:** memeriksa file berada di dalam `MEDIA_ROOT`, mengirim `FileResponse`, menaikkan
  `download_count`, dan mencatat `last_downloaded` serta pengguna bila sudah login.
- **Header:** `Content-Disposition: attachment; filename="<nama file>"` dengan nama yang sudah
  dibersihkan.

Contoh:

```text
/pengumuman/download/3f1c9a52-6a5b-4c31-9f7a-2d8e4b6c1a90/
```

ID numerik lama menghasilkan `404`. Token diambil dari admin pada inline `FilePengumuman`.

---

## Ekstrakurikuler

- **Route:** `extracurricular` (`/ektrakurikuler/`)
- **Template:** `otak_aplikasi/templates/program/ektrakurikuler/ektrakurikuler.html`
- **Query:**
  - `kategori` — slug kategori, misalnya `olahraga`.
  - `search` — cocokkan judul.
  - `page` — default `1`, 8 ekstrakurikuler pilihan per halaman.
- **Sumber data:** `ektra` dan `ektraCategory`; daftar dipisah menjadi wajib dan pilihan.
- **Cache:** `ektrakurikuler_<hash>`, 1 jam.

Contoh:

```bash
curl -s "http://127.0.0.1:8000/ektrakurikuler/?kategori=olahraga&search=futsal" -o /dev/null -w "%{http_code}\n"
```

```text
200
```

Ekstrakurikuler terbaru dipakai sebagai sorotan utama.

---

## Detail Ekstrakurikuler

- **Route:** `extracurricular_detail` (`/ektrakurikuler/<slug>/`)
- **Template:** `otak_aplikasi/templates/program/ektrakurikuler/detail_ektrakurikuler.html`
- **Sumber data:** detail ekstrakurikuler, 3 item terkait sekategori, item sebelumnya dan
  selanjutnya.
- **Efek samping:** `view_count` bertambah 1.

Contoh:

```text
/ektrakurikuler/futsal/
```

Contoh isi: pembina, jadwal, hari, lokasi, jumlah siswa aktif, prestasi, dan deskripsi kegiatan.

---

## Program Keahlian

- **Route:** `program_studi` (`/program-studi/`)
- **Template:** `otak_aplikasi/templates/program/jurusan/jurusan.html`
- **Query:** tidak ada
- **Sumber data:** seluruh `Jurusan` dengan testimoni, kompetensi, prospek karier, dan mitra
  industri; empat jurusan pertama untuk sorotan; seluruh `MitraIndustri`.
- **Cache:** `program_studi_data`, 1 jam.

Contoh:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/program-studi/
```

```text
200
```

Contoh isi: kartu jurusan bergaya kartu Laboratorium Unggulan (gambar, logo, nama, deskripsi,
kategori, durasi, kuota, serapan kerja, dan tautan detail) serta daftar mitra industri.

---

## Detail Program Keahlian

- **Route:** `program_studi_detail` (`/program-studi/<slug>/`)
- **Template:** `otak_aplikasi/templates/program/jurusan/detail_jurusan.html`
- **Sumber data:** jurusan, kompetensi hard/soft skill, fasilitas, prospek karier, sertifikasi,
  mitra industri, testimoni alumni, dan 3 jurusan lain.
- **Efek samping:** tidak menaikkan `view_count`.

Contoh:

```text
/program-studi/akuntansi/
```

Contoh isi: kaprodi, kuota, serapan kerja, daftar kompetensi, laboratorium, prospek karier, dan
testimoni alumni.

---

## Kontak

- **Route:** `kontak` (`/kontak/`)
- **Template:** `otak_aplikasi/templates/kontak/kontak.html`
- **Method:** `GET` untuk formulir, `POST` untuk mengirim pesan.
- **Field POST:** `nama`, `email`, `telepon`, `subjek`, `pesan`. `nama`, `email`, dan `pesan`
  wajib.
- **Perilaku:** validasi field, kirim email ke `RECIPIENT_ADDRESS`, tampilkan pesan sukses atau
  gagal. `reply_to` diisi email pengirim.
- **Rate limit:** 5 POST per 10 menit per IP dan path.

Contoh `GET`:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/kontak/
```

Contoh `POST` dengan CSRF (cookie dan token diambil lebih dulu):

```bash
curl -s -c cookie.txt http://127.0.0.1:8000/kontak/ > /dev/null
TOKEN=$(awk '$6 == "csrftoken" {print $7}' cookie.txt)
curl -s -b cookie.txt -o /dev/null -w "%{http_code}\n" \
  -d "csrfmiddlewaretoken=$TOKEN&nama=Budi&email=budi@example.com&subjek=Konsultasi&pesan=Halo" \
  http://127.0.0.1:8000/kontak/
```

```text
200
```

POST ke-6 dalam 10 menit menghasilkan `429` dengan header `Retry-After: 600`.

---

## Pencarian Global

- **Route:** `global_search` (`/search/`)
- **Template:** `otak_aplikasi/templates/search_results.html`
- **Query:**
  - `q` — kata kunci; kosong berarti tidak ada hasil.
  - `page` — default `1`, 9 hasil per halaman.
- **Cakupan:** berita, pengumuman, jurusan, dan ekstrakurikuler.
- **Hasil:** judul, URL, kategori, ringkasan 200 karakter, tanggal, dan gambar bila ada.

Contoh:

```bash
curl -s "http://127.0.0.1:8000/search/?q=prestasi" -o /dev/null -w "%{http_code}\n"
```

```text
200
```

Contoh isi hasil: kartu "Berita", "Pengumuman", "Jurusan", atau "Ekstrakurikuler" yang menaut ke
halaman detail masing-masing.

---

## Chatbot Tanya Radja (API)

Widget Radja dimuat otomatis di layout publik dan halaman mandiri. Endpoint-nya menerima JSON dan
mengembalikan jawaban Gemini yang sudah diformat Markdown.

- **Route:** `radja_chat` (`POST /api/radja/`)
- **Komponen:** `otak_aplikasi/templates/partials/_radja_chat.html`, `otak_aplikasi/views.py`,
  `otak_aplikasi/radja.py`, `static/js/radja-chat.js`, `static/css/radja-chat.css`
- **Field JSON:**
  - `message` — wajib, string, 1–500 karakter setelah `strip()`.
  - `history` — opsional, daftar `{role, text}` berisi maksimal 12 pesan terakhir; lebih dari itu
    dipangkas otomatis.
  - `consent` — opsional, boolean. Hanya bila bernilai `true` pertanyaan dan jawaban disimpan ke
    `RadjaChatLog` untuk riset kebutuhan pengguna. Selain itu tidak ada log riset yang dibuat.
- **Keamanan:** wajib CSRF (`X-CSRFToken`), rate limit 20 POST/10 menit per IP dan path.
- **Sumber jawaban:** konteks data sekolah dari database (profil, jurusan, ekstrakurikuler,
  pengumuman, berita, jadwal, guru, fasilitas, kontak). Di luar konteks, Radja diarahkan menjawab
  jujur dan menaut ke `/kontak/`.

| Status | Isi respons | Kapan terjadi |
| --- | --- | --- |
| `200` | `{"reply": "..."}` | Jawaban dari FAQ cache atau Gemini berhasil |
| `400` | `{"error": "..."}` | JSON tidak valid, `message` kosong/bukan teks/>500 karakter, atau `history` salah tipe |
| `403` | Halaman CSRF | Token CSRF tidak ada/kedaluwarsa |
| `405` | `{"error": "Metode tidak diizinkan."}` + `Allow: POST` | Selain `POST` |
| `429` | `{"error": "..."}` | Melebihi 20 permintaan per 10 menit |
| `503` | `{"error": "..."}` | `GEMINI_API_KEY` belum diisi atau Gemini gagal dihubungi |

Contoh JSON permintaan:

```json
{
  "message": "Apa saja program keahlian di sekolah ini?",
  "history": [
    {"role": "user", "text": "Halo Radja"},
    {"role": "model", "text": "Halo! Ada yang bisa saya bantu?"}
  ],
  "consent": false
}
```

Contoh respons sukses:

```json
{
  "reply": "**Program Keahlian**\nSMK Nurul Jadid memiliki beberapa *program keahlian* unggulan: ..."
}
```

Contoh panggilan dengan CSRF:

```bash
curl -s -c cookie.txt http://127.0.0.1:8000/ > /dev/null
TOKEN=$(awk '$6 == "csrftoken" {print $7}' cookie.txt)
curl -s -b cookie.txt \
  -H "X-CSRFToken: $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"Apa visi dan misi sekolah?","history":[]}' \
  http://127.0.0.1:8000/api/radja/
```

**FAQ cache & izin riset:** pertanyaan yang sama setelah normalisasi disimpan di `RadjaFaq`;
setelah ditanya 3 kali (`RADJA_FAQ_MIN_ASK_COUNT`), permintaan berikutnya dijawab dari database
tanpa memanggil Gemini hingga kedaluwarsa 7 hari (`RADJA_FAQ_TTL_DAYS`). Pertanyaan di bawah 10
karakter atau kurang dari 2 kata tidak di-cache. Data percakapan hanya disimpan ke `RadjaChatLog`
bila pengguna mencentang izin riset (`consent: true`), tanpa IP atau identitas akun. Detail
arsitektur, admin, dan troubleshooting ada di [`radja.md`](radja.md).

---

## Panel Admin

- **URL:** `/admin/`
- **Login:** `/admin/login/`
- **Tema:** Jazzmin dengan CSS kustom di `static/css/jazzmin-custom.css`.
- **Konten yang dikelola:** berita dan kategori, **Tim Redaksi** (logo tim, nama, deskripsi,
  pilihan anggota yang sudah dibuat) dan **Anggota Tim Redaksi** (foto, nama, job/peran, deskripsi,
  kontak seperti WhatsApp/Instagram/GitHub, status aktif), pengumuman dan lampiran, jurusan beserta
  data turunannya, ekstrakurikuler, fasilitas lab, guru/staf, mata pelajaran, mitra industri,
  statistik sekolah, **FAQ Radja** (`RadjaFaq`), dan **Log Riset Radja** (`RadjaChatLog`).
- **Urutan konten:** **Anggota Tim Redaksi** dan **Layanan** memakai drag-and-drop di daftar admin;
  input angka `urutan` tidak tampil di form. `Kelas`, `GaleriFoto`, dan `StrukturSekolah` memakai
  urutan otomatis. `FotoTalent` memilih `section` secara eksplisit.
- **Redaksi Berita:** anggota dibuat lebih dulu di menu Anggota Tim Redaksi, lalu dipilih lewat
  field `anggota` pada form Tim Redaksi (bukan input inline). Form Berita cukup memilih
  `tim_redaksi`; halaman detail otomatis mengambil anggota aktif yang terpaut pada tim tersebut
  tanpa field pilihan anggota terpisah di form berita.
- **FAQ Radja:** menampilkan pertanyaan, `ask_count`, `hit_count`, status `is_cached` dan
  `is_active`; jawaban bisa disunting, entri bisa dinonaktifkan, atau dihapus. Kolom pertanyaan
  dan kunci bersifat read-only agar pencocokan cache tetap konsisten.
- **Log Riset Radja:** daftar pertanyaan dan jawaban dari pengguna yang memberi izin riset. Hanya
  bisa dibaca dan dihapus (tanpa tambah/edit) agar catatan riset tetap utuh tanpa identitas.
- **Dashboard admin:** grafik **Pencarian AI Terpopuler (Top 5)** menampilkan pertanyaan Radja
  yang paling sering dicari berdasarkan total `ask_count + hit_count` dari `RadjaFaq`.
- **Editor:** CKEditor 5 pada field isi berita, pengumuman, dan ekstrakurikuler.

Contoh:

```text
http://127.0.0.1:8000/admin/
```

Rate limit login: 5 POST per 5 menit per IP. Percobaan ke-6 menghasilkan `429`.

---

## Verifikasi Cepat Semua Halaman

Dengan server berjalan di `127.0.0.1:8000`:

```bash
for path in / /profil-sekolah/ /fasilitas/ /berita/ /pengumuman/ /ektrakurikuler/ \
            /program-studi/ /kontak/ "/search/?q=prestasi"; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:8000$path")
  printf "%-28s %s\n" "$path" "$code"
done
```

Semua baris harus `200`. Halaman detail diuji terpisah memakai slug dari database.

---

## Lihat Juga

- [Pusat Dokumentasi](README.md)
- [README utama](../README.md)
- [Panduan Chatbot Tanya Radja](radja.md)
- [DESIGN.md](../DESIGN.md)
