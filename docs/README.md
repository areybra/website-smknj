# Pusat Dokumentasi

> **Portal Web SMK Nurul Jadid** — dokumentasi untuk pengelola, pengembang, dan operator server.
> Semua dokumen ditulis dalam Bahasa Indonesia dan mengikuti kondisi kode saat ini.

[![Dokumentasi](https://img.shields.io/badge/dokumentasi-lengkap-0047AB)](#peta-dokumentasi)
[![Bahasa](https://img.shields.io/badge/bahasa-Indonesia-E11D48)](#)
[![Django](https://img.shields.io/badge/Django-4.2_LTS-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)

---

## Peta Dokumentasi

| Dokumen | Fokus | Cocok dibaca saat |
| --- | --- | --- |
| [README utama](../README.md) | Ringkasan proyek, fitur, teknologi, instalasi, konfigurasi, keamanan, deploy | Pertama kali mengenal proyek atau menyiapkan server |
| [Panduan halaman](pages.md) | Route, parameter, sumber data, cache, dan contoh respons tiap halaman | Menambah/mengubah halaman atau menguji endpoint |
| [Chatbot Tanya Radja](radja.md) | Arsitektur, FAQ cache, API, admin, keamanan, dan troubleshooting chatbot | Mengelola atau men-debug fitur Radja |
| [DESIGN.md](../DESIGN.md) | Token warna, tipografi, komponen, dan aturan desain | Membuat komponen UI baru atau merapikan tampilan |
| [`screenshots/`](screenshots/) | Tangkapan layar beranda, berita, jurusan, profil, dan widget Radja | Menyusun pratinjau atau laporan |

---

## Alur Baca Cepat

```mermaid
flowchart TD
    A[Mulai] --> B{Pengguna baru?}
    B -->|Ya| C[README utama]
    B -->|Tidak| D{Topik yang dicari}
    C --> D
    D -->|Halaman & route| E[docs/pages.md]
    D -->|Chatbot Radja| F[docs/radja.md]
    D -->|Tampilan & token desain| G[DESIGN.md]
    E --> H[Kode di otak_aplikasi/]
    F --> H
    G --> H
```

| Peran | Mulai dari | Lanjut ke |
| --- | --- | --- |
| Pengembang baru | [README utama](../README.md) bagian Instalasi Lokal | [Panduan halaman](pages.md) dan [Radja](radja.md) |
| Operator server | [README utama](../README.md) bagian Produksi | [Variabel Lingkungan](../README.md#variabel-lingkungan) |
| Pengelola konten | [Panduan halaman](pages.md) bagian Panel Admin | Menu **FAQ Radja** dan **Log Riset Radja** di admin |
| Desainer/UI | [DESIGN.md](../DESIGN.md) | `static/css/radja-chat.css` dan template terkait |

---

## Prinsip Dokumentasi

- **Sesuai kode:** route, nama field, nilai default, dan status code harus mencerminkan implementasi
  saat ini.
- **Dua arah:** setiap fitur penting di README menaut ke dokumen detailnya, dan setiap dokumen
  detail menaut balik ke README.
- **Aman:** jangan menulis API key, kata sandi database, isi `local_settings.py`, `deploy.env`,
  atau data pribadi siswa ke dokumentasi.
- **Ramah pemindai:** gunakan tabel, diagram, callout, dan contoh perintah yang bisa langsung
  disalin.
- **Sinkron saat berubah:** perbarui dokumen yang sama dalam commit yang mengubah route,
  parameter, perilaku halaman, atau konfigurasi.

> **Catatan:** pastikan tautan relatif tetap valid setelah memindahkan atau menambah dokumen.
