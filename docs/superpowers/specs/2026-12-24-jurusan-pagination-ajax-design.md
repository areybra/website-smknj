# Paginasi Jurusan Beranda Tanpa Reload (AJAX Partial Swap)

## Tujuan
Klik titik halaman atau tombol "Lihat Selanjutnya" pada daftar Program Studi di beranda mengganti kartu jurusan di tempat, tanpa reload halaman dan tanpa melompat ke atas. URL mencerminkan halaman (`?jurusan_page=N`), tombol back/forward browser bekerja, dan tanpa JavaScript link tetap membuka halaman yang benar.

## Ruang Lingkup
- View `beranda` (`otak_aplikasi/views.py`), template `otak_aplikasi/templates/index.html`, dan partial baru `otak_aplikasi/templates/partials/_jurusan_pagination.html`.
- Script baru `static/js/jurusan-pagination.js`; script pagination inline lama di `index.html` dihapus.
- Jumlah kartu per halaman sekarang tetap 4 (sebelumnya 4 desktop, 2 mobile/tablet) agar nomor halaman dan URL konsisten di semua ukuran layar.

## Non-Goals
- Tidak mengubah daftar kartu jurusan di halaman lain (program studi, navbar, dsb.).
- Filter/pencarian beranda (pemilih kelas jadwal) tidak ikut di-AJAX-kan.

## Pendekatan
AJAX partial swap dengan progressive enhancement, sama seperti paginasi Berita:

1. Kartu, titik halaman, dan tombol berikutnya dipindah ke partial `_jurusan_pagination.html` di dalam container `#jurusan-pagination[data-jurusan-pagination]`.
2. `beranda` memaginasi `list(context['jurusan_list'])` dengan `Paginator(..., 4)` berdasarkan `request.GET['jurusan_page']` tanpa mengubah dict cache. Jika header `X-Requested-With: fetch`, view merender partial saja; selain itu halaman penuh. Respons memasang `Vary: X-Requested-With`.
3. Titik halaman dan tombol berikutnya dirender server sebagai link `?jurusan_page=N#jurusan`, sehingga tetap berfungsi tanpa JavaScript.
4. `jurusan-pagination.js` mencegat klik link paginasi, `fetch()` URL bersih (tanpa hash), mengganti isi container, `history.pushState`, menangani `popstate` untuk back/forward, mengumumkan status lewat `#jurusan-status` (`aria-live`), memindahkan fokus ke container tanpa scroll (`preventScroll`), dan fallback ke navigasi biasa jika request gagal.
5. `#jurusan-status` sengaja berada di luar container agar live region tidak ikut diganti.

## Verifikasi
- Test Django `JurusanPaginationTests`: halaman penuh memuat container, 4 kartu halaman 1, link `?jurusan_page=2#jurusan`; halaman 2 memuat 2 kartu tersisa; request `fetch` hanya mengembalikan partial tanpa `<!DOCTYPE>`/navbar; filter halaman terbawa dan `Vary` terpasang; partial memakai context cache; header lain tetap halaman penuh.
- Playwright: penanda `window` tetap sama (tanpa reload), URL berubah ke `/?jurusan_page=2`, kartu berganti 4 → 2 → 4, status `aria-live` terisi, posisi scroll tidak kembali ke 0, tombol back browser mengembalikan halaman 1.
