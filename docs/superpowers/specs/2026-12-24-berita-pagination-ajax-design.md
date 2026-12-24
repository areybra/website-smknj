# Paginasi Berita Tanpa Reload (AJAX Partial Swap)

## Tujuan
Klik paginasi di halaman Berita mengganti daftar berita di tempat, tanpa reload halaman dan tanpa melompat ke paling atas. URL tetap mencerminkan halaman (`?page=N`), tombol back/forward browser tetap berfungsi, dan tanpa JavaScript link tetap bekerja seperti biasa.

## Ruang Lingkup
- Halaman `/berita/` (`otak_aplikasi/views.py::berita`, `templates/berita/berita.html`).
- Paginasi kartu Program Studi di beranda sudah in-place lewat JS (`jurusan-card`), jadi tidak diubah.

## Non-Goals
- Filter kategori dan pencarian tetap memakai navigasi penuh (bukan bagian tugas ini).
- Halaman paginasi lain (pengumuman, fasilitas, ekstrakurikuler, pencarian) tidak diubah.
- Tidak menambah library HTMX/Turbo atau mengubah situs menjadi SPA.

## Pendekatan yang Dipilih
AJAX partial swap dengan progressive enhancement:

1. Blok daftar berita + navigasi halaman dipisah ke partial `templates/berita/_berita_results.html` di dalam container `#berita-results[data-berita-results]`.
2. View `berita` tetap memakai `Paginator` dan cache context yang sama. Jika header `X-Requested-With: fetch`, view merender partial saja; selain itu merender halaman penuh. Respons memasang `Vary: X-Requested-With`.
3. `static/js/berita-pagination.js` (delegasi event di container) mencegat klik link paginasi, memanggil `fetch()` dengan header tersebut, mengganti `innerHTML` container, memperbarui URL lewat `history.pushState`, menangani `popstate` untuk back/forward, mengumumkan halaman lewat `aria-live`, memindahkan fokus ke container, dan menggulir ke awal daftar (`scroll-mt-24`), bukan ke atas halaman.
4. Jika request gagal, JS fallback ke navigasi biasa (`window.location.assign`). Klik dengan Ctrl/Cmd/Shift/tombol tengah dibiarkan berjalan normal.

Alternatif yang ditolak: client-side pagination (semua berita dikirim sekaligus, URL tidak berubah) dan HTMX/Turbo/SPA (dependensi baru atau tulis ulang frontend).

## Verifikasi
- Test Django `BeritaPaginationTests`: halaman penuh memuat container dan script; request `X-Requested-With: fetch` hanya mengembalikan partial tanpa `<!DOCTYPE>`/masthead; filter `search`/`kategori` tetap terbawa; partial bekerja setelah context ter-cache; header lain tetap mendapat halaman penuh.
- Playwright: penanda `window` tetap sama setelah pindah halaman (tanpa reload), URL berubah ke `?page=2`, judul pertama berubah, scroll berhenti di awal daftar (bukan 0), `aria-live` terisi, back/forward browser mengganti konten kembali, dan paginasi jurusan beranda tetap in-place.
