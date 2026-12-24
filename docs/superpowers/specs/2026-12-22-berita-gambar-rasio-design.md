# Rasio Gambar Berita Mengikuti Gambar Asli

## Tujuan
Gambar berita di halaman publik tidak lagi dipaksa masuk frame tetap 4:3/16:10 lalu dipotong. Frame mengikuti rasio asli gambar yang diunggah: 9:16 tampil portrait 9:16, 4:3 tampil landscape 4:3, 1:1 tampil persegi, dan rasio lain mengikuti gambar.

## Ruang Lingkup
- Halaman `/berita/`: gambar berita utama di hero, berita utama di daftar, dan kartu berita lainnya.
- Halaman detail `/berita/<slug>/`: gambar utama dan thumbnail Trending.
- Beranda: seksi "Berita & Prestasi" (kartu utama dan kartu lainnya).

## Non-Goals
- Tidak mengubah proses upload/kompresi atau skema database.
- Tidak mengubah teks, badge kategori, layout kolom, atau halaman selain gambar berita.
- Tidak memotong gambar di dalam frame.

## Pendekatan
1. **CSS `object-fit: contain` di frame tetap** — gambar utuh tetapi muncul letterbox dan frame tetap 4:3; tidak memenuhi permintaan "9:16 tampil 9:16".
2. **Mengatur `aspect-ratio` dari dimensi file di server** — butuh pembacaan file per gambar dan penanganan fallback.
3. **Gambar sebagai elemen `<img>` dengan `width:100%; height:auto` (dipilih)** — rasio asli otomatis menentukan tinggi frame tanpa crop, tanpa query/IO tambahan, dan tanpa migrasi. Untuk halaman detail, tinggi dibatasi `max-h-[70vh]` dengan lebar `auto` sehingga gambar 9:16 tidak terlalu memanjang.

## Perilaku
- Semua gambar berita dirender sebagai `<img>` (bukan background `bg-cover`), dengan `w-full h-auto` dan `block`; hover zoom tetap dipertahankan.
- Placeholder tetap `static/images/placeholder/warm.svg` jika gambar kosong.
- Grid kartu berita memakai `items-start`; kartu tidak dipaksa sama tinggi mengikuti gambarnya.
- Halaman detail: figure `w-fit max-w-full mx-auto`; gambar `w-auto h-auto max-w-full max-h-[70vh] mx-auto`; caption tetap overlay di bawah gambar.
- Badge kategori dan overlay gradient pada hero tetap sama.

## Verifikasi
- Test Django: halaman daftar, detail, dan beranda merender `<img>` untuk gambar berita tanpa kelas crop/rasio tetap pada gambar berita, serta `max-h-[70vh]` di detail.
- Uji browser (Playwright) dengan gambar uji 9:16, 4:3, dan 1:1: ukuran tampil sesuai rasio, tanpa overflow horizontal, di desktop dan mobile.
