# Chatbot Tanya Radja

> **Asisten Informasi SMK Nurul Jadid** — menjawab pertanyaan seputar sekolah berdasarkan data
> database, memformat jawaban dengan Markdown aman, menyimpan pertanyaan yang sering muncul
> sebagai FAQ agar tidak selalu memanggil Gemini, dan menyediakan izin log riset opsional.

[![Backend](https://img.shields.io/badge/backend-Django_%2B_urllib-092E20?logo=django&logoColor=white)](#arsitektur)
[![Model](https://img.shields.io/badge/default_model-gemini--3.5--flash--lite-4285F4?logo=google&logoColor=white)](#konfigurasi)
[![Tests](https://img.shields.io/badge/tests-27_radja_lulus-2E7D32)](#pengujian)
[![Kembali](https://img.shields.io/badge/kembali-pusat_dokumentasi-475569)](README.md)

---

## Daftar Isi

- [Ringkasan Fitur](#ringkasan-fitur)
- [Arsitektur](#arsitektur)
- [Alur Menjawab](#alur-menjawab)
- [FAQ Cache](#faq-cache)
- [Log Riset Pengguna](#log-riset-pengguna)
- [Konfigurasi](#konfigurasi)
- [Panel Admin Radja](#panel-admin-radja)
- [Kontrak API](#kontrak-api)
- [Keamanan dan Privasi](#keamanan-dan-privasi)
- [Deploy dan Migrasi](#deploy-dan-migrasi)
- [Troubleshooting](#troubleshooting)
- [Pengujian](#pengujian)

---

## Ringkasan Fitur

- Widget chat mengambang berlabel **Asisten Informasi SMK Nurul Jadid** yang ringkas di ponsel dan
  desktop.
- Jawaban hanya bersumber dari data sekolah di database; di luar topik diarahkan sopan ke
  halaman Kontak.
- Format kaya: tebal, miring, kode, coret, daftar berpoin/bernomor, heading baris tebal, dan
  tautan sumber yang dapat diklik.
- Tautan internal mengarah ke halaman situs; tautan eksternal dibuka di tab baru dengan
  `rel="noopener noreferrer"`.
- Riwayat percakapan disimpan di `sessionStorage` browser (maks. 12 pesan, 1200 karakter per
  pesan) dan hilang saat sesi/tab ditutup.
- FAQ cache database: pertanyaan berulang dilayani tanpa memanggil Gemini setelah ambang tercapai.
- Izin riset opsional: checkbox di panel chat (default tidak dicentang) disimpan di `localStorage`;
  percakapan hanya dicatat ke `RadjaChatLog` bila pengguna memberi izin.
- Dashboard admin menampilkan grafik **Pencarian AI Terpopuler (Top 5)** dari pertanyaan Radja.
- Dapat dikelola lewat admin Django menu **FAQ Radja** dan **Log Riset Radja**.

---

## Arsitektur

| Lapisan | Berkas | Tanggung jawab |
| --- | --- | --- |
| Markup widget | `otak_aplikasi/templates/partials/_radja_chat.html` | Panel, form, saran pertanyaan, checkbox izin riset, CSRF token, endpoint data |
| Gaya | `static/css/radja-chat.css` | Layout compact, bubble, rich text, checkbox izin, shape dekoratif, reduced motion |
| Interaksi | `static/js/radja-chat.js` | Riwayat sesi, izin riset `localStorage`, fetch POST, typing state, renderer Markdown aman, auto-link |
| View proxy | `otak_aplikasi/views.py` (`radja_chat`) | Validasi request, CSRF, rate limit, panggil FAQ/Gemini, simpan log riset bila `consent=true` |
| Logika inti | `otak_aplikasi/radja.py` | Konteks sekolah, prompt, panggilan Gemini REST, normalisasi & cache FAQ, pencatatan log riset |
| Model | `otak_aplikasi/models.py` (`RadjaFaq`, `RadjaChatLog`) | Penyimpanan FAQ beserta penghitung, dan log riset tanpa identitas pengguna |
| Admin | `otak_aplikasi/admin.py` (`RadjaFaqAdmin`, `RadjaChatLogAdmin`) | Kelola FAQ; baca/hapus log riset (read-only) |
| Dashboard | `otak_aplikasi/dashboard.py`, `templates/admin/index.html`, `static/js/admin-dashboard-charts.js` | Grafik realtime termasuk Top 5 pencarian AI dari `RadjaFaq` |

```mermaid
flowchart TD
    U[Pengguna] --> W[Widget Radja]
    W -->|POST /api/radja/ + consent| V[radja_chat view]
    V --> N[Normalisasi pertanyaan]
    N --> Q{FAQ cocok, aktif,<br/>belum kedaluwarsa?}
    Q -->|Ya| H[hit_count +1]
    H --> R[Jawaban FAQ]
    Q -->|Tidak| C[Bangun konteks dari database]
    C --> G[Gemini REST API]
    G --> S[record_radja_faq<br/>ask_count +1]
    S --> R2[Render Markdown aman]
    R --> R2
    R2 --> L{consent = true?}
    L -->|Ya| LG[Simpan RadjaChatLog]
    L -->|Tidak| U
    LG --> U
```

> **Tanpa dependency baru:** panggilan Gemini memakai `urllib.request` dari pustaka standar
> Python. Tidak ada SDK tambahan di `requirements.txt`.

---

## Alur Menjawab

1. Browser mengirim `POST /api/radja/` berisi `message`, `history` (maks. 12 pesan terakhir), dan
   `consent` (boolean izin riset).
2. View memvalidasi JSON, tipe field, panjang pesan (maks. 500 karakter), dan CSRF.
3. `answer_radja()` mencari jawaban FAQ lebih dulu.
4. Bila tidak ada cache yang berlaku, `generate_radja_reply()` menyusun konteks dari database
   (identitas sekolah, visi/misi, jurusan, ekstrakurikuler, pengumuman, berita, jadwal, guru/staf,
   fasilitas, kontak), menambahkan aturan sistem, lalu memanggil Gemini REST.
5. Jawaban Gemini yang berhasil disimpan/diperbarui di `RadjaFaq`.
6. Bila `consent` bernilai boolean `true`, view menyimpan pertanyaan dan jawaban ke `RadjaChatLog`
   (termasuk jawaban yang dilayani dari cache FAQ).
7. Browser merender jawaban memakai DOM API (`renderRichText`) dan menyimpannya ke
   `sessionStorage` dengan kunci `smknj.radja.history.v1`.

Prompt sistem memperkenalkan Radja sebagai asisten informasi SMK Nurul Jadid dan mewajibkan
jawaban ringkas (sekitar 60–120 kata), berbahasa Indonesia, hanya dari konteks sekolah, serta
memakai Markdown dan URL yang benar-benar ada di konteks.

---

## FAQ Cache

Tabel `RadjaFaq` menyimpan:

| Field | Keterangan |
| --- | --- |
| `question` | Teks pertanyaan terakhir dari pengguna (read-only di admin) |
| `question_key` | SHA-256 dari pertanyaan ternormalisasi, unik |
| `answer` | Jawaban Markdown terakhir dari Gemini |
| `ask_count` | Berapa kali pertanyaan ini dijawab Gemini |
| `hit_count` | Berapa kali jawaban dilayani dari cache |
| `is_cached` | `True` setelah `ask_count` mencapai ambang |
| `is_active` | `False` menonaktifkan cache untuk pertanyaan tersebut |
| `created_at`, `updated_at` | Waktu pembuatan dan pembaruan terakhir |

### Aturan normalisasi

- Huruf kecil, tanda baca/simbol diganti spasi, spasi ganda dirapikan.
- Contoh: `"  Apa saja PROGRAM keahlian?? "` dan `"apa saja program keahlian"` berbagi satu
  `question_key`.
- Pesan kurang dari **10 karakter** atau kurang dari **2 kata** tidak pernah di-cache.

### Siklus cache

```mermaid
stateDiagram-v2
    [*] --> Kandidat: Gemini berhasil & pertanyaan memenuhi syarat
    Kandidat --> Kandidat: ask_count < ambang
    Kandidat --> Cached: ask_count >= RADJA_FAQ_MIN_ASK_COUNT
    Cached --> Cached: hit (hit_count +1), belum kedaluwarsa
    Cached --> Kandidat: kedaluwarsa (> RADJA_FAQ_TTL_DAYS)<br/>atau is_active = False
    Cached --> Nonaktif: admin set is_active = False
    Nonaktif --> Kandidat: diaktifkan lagi & dipanggil Gemini
```

- Permintaan yang cocok dengan entri `is_cached=True`, `is_active=True`, dan belum kedaluwarsa
  **tidak memanggil Gemini**; view hanya menaikkan `hit_count`.
- Setelah TTL lewat, permintaan berikutnya memanggil Gemini lalu memperbarui jawaban dan
  `updated_at`; `ask_count` ikut bertambah.
- Kegagalan Gemini (`RadjaServiceError`) tidak membuat atau mengubah FAQ.
- FAQ hanya menyimpan teks pertanyaan, jawaban, dan penghitung; tidak ada IP atau identitas
  pengguna.

---

## Log Riset Pengguna

Panel chat menampilkan checkbox **"Izinkan data percakapan disimpan untuk riset kebutuhan pengguna
(tanpa nama, IP, atau identitas akun)"** dengan kondisi awal tidak dicentang. Pilihan pengguna
disimpan di `localStorage` dengan kunci `smknj.radja.consent.v1` dan dikirim sebagai `consent` di
setiap request.

Tabel `RadjaChatLog` menyimpan:

| Field | Keterangan |
| --- | --- |
| `question` | Teks pertanyaan pengguna (maks. 500 karakter) |
| `answer` | Jawaban Radja yang berhasil dikirim |
| `created_at` | Waktu pencatatan |

Aturan pencatatan:

- Hanya request dengan `consent: true` (boolean JSON) yang membuat entri; `consent: false`, field
  kosong, atau string `"true"` tidak dicatat.
- Log dibuat setelah jawaban berhasil diperoleh, baik dari Gemini maupun cache FAQ.
- Kegagalan validasi, rate limit, atau Gemini tidak membuat log.
- Tidak ada IP, ID pengguna, ID sesi, atau data identitas lain yang disimpan.
- FAQ cache operasional tetap anonim dan berjalan terlepas dari izin riset.
- Log dapat dibaca dan dihapus melalui admin **Log Riset Radja**.

---

## Konfigurasi

Nilai dibaca di `web_smknj/settings.py` (dapat diisi lewat environment atau `local_settings.py`
untuk pengembangan):

| Variabel | Default | Keterangan |
| --- | --- | --- |
| `GEMINI_API_KEY` | kosong | **Wajib** untuk fitur Radja. Isi hanya di server/env; kosong membuat endpoint mengembalikan `503` |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model Gemini REST yang dipanggil |
| `GEMINI_API_BASE` | `https://generativelanguage.googleapis.com/v1beta` | Basis URL API Gemini |
| `GEMINI_REQUEST_TIMEOUT` | `25` | Batas waktu request Gemini (detik) |
| `GEMINI_MAX_OUTPUT_TOKENS` | `512` | Batas token output jawaban |
| `RADJA_FAQ_MIN_ASK_COUNT` | `3` | Jumlah kemunculan sebelum jawaban ditandai cached |
| `RADJA_FAQ_TTL_DAYS` | `7` | Umur cache FAQ dalam hari; `0` berarti tidak kedaluwarsa |

> **Jangan pernah** menaruh `GEMINI_API_KEY` di template, JavaScript, README, atau commit git.
> Untuk produksi, isi lewat environment cPanel/`deploy.env`; untuk lokal lewat
> `web_smknj/local_settings.py` yang sudah di-gitignore.

Rate limit endpoint diatur di `RATE_LIMIT_RULES` (`web_smknj/settings.py`):

```python
'/api/radja/': (20, 600),  # 20 POST per 10 menit per IP dan path
```

---

## Panel Admin Radja

### FAQ Radja

Buka **Admin → FAQ Radja** (`/admin/otak_aplikasi/radjafaq/`).

| Aksi | Caranya |
| --- | --- |
| Lihat pertanyaan tersering | Urutan default: `ask_count` terbanyak, lalu terbaru |
| Cari pertanyaan/jawaban | Kolom pencarian di atas daftar |
| Filter cache/aktif | Filter samping `is_cached` dan `is_active` |
| Sunting jawaban | Buka entri → ubah kolom **Jawaban tersimpan** → simpan |
| Aktif/nonaktifkan cepat | Edit inline kolom `is_cached`/`is_active` di daftar |
| Hapus cache | Pilih entri → aksi hapus |

Kolom `question`, `question_key`, `ask_count`, `hit_count`, dan timestamp bersifat read-only agar
kunci pencocokan cache tidak berubah saat admin menyunting jawaban. Menonaktifkan entri membuat
pertanyaan itu kembali diteruskan ke Gemini pada permintaan berikutnya.

### Log Riset Radja

Buka **Admin → Log Riset Radja** (`/admin/otak_aplikasi/radjachatlog/`).

- Daftar menampilkan cuplikan pertanyaan dan waktu pencatatan, dengan filter tanggal dan pencarian.
- Halaman detail menampilkan pertanyaan dan jawaban lengkap secara read-only.
- Entri tidak dapat ditambah atau disunting dari admin; admin hanya dapat membaca atau menghapus.
- Log hanya berisi data dari pengguna yang mencentang izin riset.

### Grafik Pencarian AI (Dashboard Admin)

Dashboard admin menampilkan kartu **Pencarian AI Terpopuler (Top 5)**. Data diambil dari
`RadjaFaq` dengan nilai total `ask_count + hit_count`, diurutkan menurun. Label batang dipendekkan
bila panjang, sedangkan tooltip menampilkan pertanyaan lengkap beserta rincian berapa kali dijawab
Gemini dan berapa kali dilayani dari cache. Data disajikan oleh endpoint `admin_dashboard_api`
pada kunci `charts.top_radja_searches`.

---

## Kontrak API

### Request

`POST /api/radja/` dengan header `Content-Type: application/json` dan `X-CSRFToken`.

| Field | Tipe | Wajib | Keterangan |
| --- | --- | --- | --- |
| `message` | string | Ya | Setelah `trim()` harus 1–500 karakter |
| `history` | array | Tidak | Daftar `{role, text}`; `role` `user`/`model`; maks. 12 item terakhir dipakai |
| `consent` | boolean | Tidak | Harus persis `true` agar log riset `RadjaChatLog` disimpan; default tidak mencatat |

Contoh:

```json
{
  "message": "Apa visi dan misi sekolah?",
  "history": [],
  "consent": false
}
```

### Respons

| Status | Bentuk | Keterangan |
| --- | --- | --- |
| `200` | `{"reply": "..."}` | Jawaban dari FAQ atau Gemini |
| `400` | `{"error": "..."}` | JSON tidak valid, field salah, pesan kosong/terlalu panjang |
| `403` | Halaman error CSRF | Token CSRF tidak dikirim/kedaluwarsa |
| `405` | `{"error": "Metode tidak diizinkan."}` | Bukan `POST`; header `Allow: POST` disertakan |
| `429` | `{"error": "..."}` | Rate limit 20 POST/10 menit terlampaui |
| `503` | `{"error": "..."}` | API key belum diatur atau Gemini gagal dihubungi |

Contoh `curl` lokal dengan CSRF:

```bash
curl -s -c cookie.txt http://127.0.0.1:8000/ > /dev/null
TOKEN=$(awk '$6 == "csrftoken" {print $7}' cookie.txt)
curl -s -b cookie.txt \
  -H "X-CSRFToken: $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"Apa visi dan misi sekolah?","history":[],"consent":false}' \
  http://127.0.0.1:8000/api/radja/
```

```json
{"reply": "Halo! Saya Radja, asisten informasi SMK Nurul Jadid. ..."}
```

---

## Keamanan dan Privasi

- **API key server-side:** hanya dibaca di proses Django; tidak pernah dikirim ke browser.
- **CSRF:** endpoint membutuhkan token CSRF (diambil dari form widget).
- **XSS:** renderer Markdown tidak memakai `innerHTML`; node dibuat dengan DOM API dan teks diisi
  lewat `textContent`. Hanya tautan relatif situs dan `http(s)://` yang diterima; skema seperti
  `javascript:` atau `data:` ditolak. Link eksternal memakai `target="_blank"` dan
  `rel="noopener noreferrer"`.
- **Batasan input:** pesan maks. 500 karakter; riwayat server dipangkas ke 12 pesan; riwayat
  browser maks. 12 pesan.
- **Rate limit:** 20 POST per 10 menit per IP dan path, memakai cache lokal per proses.
- **Prompt injection:** aturan sistem melarang membocorkan instruksi/konteks mentah dan membatasi
  jawaban hanya pada topik sekolah.
- **Privasi FAQ:** hanya teks pertanyaan, jawaban, dan penghitung yang disimpan.
- **Privasi log riset:** `RadjaChatLog` hanya diisi bila pengguna mengirim `consent: true`; berisi
  pertanyaan, jawaban, dan waktu tanpa IP, ID pengguna, atau ID sesi.
- **Header keamanan & HTTPS:** mengikuti konfigurasi produksi utama (`X-Frame-Options`, HSTS,
  cookie secure, dll.).

---

## Deploy dan Migrasi

1. Pastikan kode terbaru sudah ter-deploy dan migration diterapkan:

   ```bash
   python manage.py migrate
   ```

   Migration `otak_aplikasi.0031_radjafaq` membuat tabel FAQ dan
   `otak_aplikasi.0032_radjachatlog` membuat tabel log riset.

2. Isi environment server:

   ```env
   GEMINI_API_KEY=...
   GEMINI_MODEL=gemini-3.5-flash-lite
   # Opsional
   RADJA_FAQ_MIN_ASK_COUNT=3
   RADJA_FAQ_TTL_DAYS=7
   ```

3. Pastikan server dapat mengakses HTTPS keluar ke `generativelanguage.googleapis.com`.
4. Restart aplikasi (cPanel: `touch tmp/restart.txt`; Waitress: jalankan ulang `deploy.bat`).
5. Bila baru mengubah aset CSS/JS, naikkan query versi `?v=` pada template yang memuat
   `radja-chat.css`/`radja-chat.js` serta `admin-dashboard-charts.js`, lalu lakukan hard refresh.

> **Karena `DEBUG=False` di produksi**, template di-cache. Perubahan template baru aktif setelah
> proses aplikasi di-restart, bukan hanya reload halaman.

---

## Troubleshooting

| Gejala | Kemungkinan penyebab | Solusi |
| --- | --- | --- |
| `503` "Radja belum dikonfigurasi" | `GEMINI_API_KEY` kosong di environment proses | Isi env/`local_settings.py`, lalu restart server |
| `503` "Maaf, Radja sedang tidak dapat menjawab" | Gemini menolak (kuota/model) atau jaringan keluar gagal | Cek log server, ketersediaan model, dan akses HTTPS keluar |
| `429` "Terlalu banyak pertanyaan..." | Melebihi 20 POST/10 menit | Tunggu jendela rate limit habis; pertimbangkan mengatur ulang `RATE_LIMIT_RULES` |
| Jawaban tampil sebagai `**teks**` / `[label](/url/)` | Browser memakai JS lama dari cache | Naikkan `?v=` di template, restart server bila perlu, hard refresh |
| Panel/form tampil tanpa widget | Template belum memuat partial atau JS gagal dimuat | Cek `_radja_chat.html`, status 200 berkas statis, dan console browser |
| FAQ tidak pernah bertambah | Pesan <10 karakter/<2 kata, Gemini gagal, atau tabel belum dimigrasi | Cek syarat cache, log Gemini, dan jalankan `manage.py migrate` |
| Pertanyaan sama tetap memanggil Gemini | `ask_count` belum mencapai ambang, cache kedaluwarsa, atau entri `is_active=False` | Cek halaman admin FAQ Radja dan nilai env |
| Log riset selalu kosong | Checkbox izin tidak dicentang, `consent` bukan boolean `true`, atau permintaan gagal | Pastikan pengguna mencentang izin dan cek log server; log tidak dibuat untuk respons gagal |
| Grafik Top 5 pencarian kosong | Belum ada entri `RadjaFaq` atau browser memakai JS dashboard lama | Pastikan Radja sudah pernah dipakai, cek `?v=` pada `admin-dashboard-charts.js`, restart server, hard refresh |
| Checkbox izin tidak tersimpan | `localStorage` diblokir mode privat/kebijakan browser | Izin tetap berlaku untuk sesi terbuka; pengguna perlu mencentang ulang di sesi berikutnya |
| Tabel `radja` tidak ditemukan | Migration belum diterapkan di server | Jalankan `python manage.py migrate` untuk membuat tabel FAQ dan log riset |

---

## Pengujian

```bash
# Test khusus Radja (konteks, prompt, FAQ, izin riset, endpoint, CSRF, rate limit, template)
python manage.py test otak_aplikasi.test_radja

# Seluruh suite aplikasi
python manage.py test otak_aplikasi

# Pemeriksaan tambahan
python manage.py check
python manage.py makemigrations --check --dry-run
node --check static/js/radja-chat.js
node --check static/js/admin-dashboard-charts.js
```

Yang dicakup 27 test Radja antara lain: konteks dari database dan pembersihan HTML/script, prompt
Markdown/tautan sumber, normalisasi pertanyaan, ambang cache, cache hit tanpa Gemini, TTL,
entri nonaktif, pesan pendek, kegagalan Gemini, validasi endpoint, CSRF, rate limit, aset widget di
halaman publik, izin log riset (hanya `consent: true`), log untuk jawaban cache, dan field log tanpa
identitas pengguna.

---

## Dokumen Terkait

- [Pusat Dokumentasi](README.md)
- [Panduan Halaman](pages.md)
- [README utama](../README.md)
- [DESIGN.md](../DESIGN.md)
