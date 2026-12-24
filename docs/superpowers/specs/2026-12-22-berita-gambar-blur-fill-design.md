# Blur-Fill Gambar Berita untuk Kartu Simetris

## Tujuan
Semua kartu berita memakai frame media yang seragam (4:3) sehingga tinggi dan bentuk kartu simetris, tanpa memotong gambar utama. Area kosong akibat perbedaan rasio gambar diisi versi blur dari gambar itu sendiri.

## Ruang Lingkup
- Halaman `/berita/`: gambar hero, kartu berita utama, dan kartu berita lainnya.
- Beranda: kartu di seksi "Berita & Prestasi".
- Thumbnail Trending dan Berita Terkait di halaman detail berita.
- Placeholder `static/images/placeholder/warm.svg` tetap dipakai untuk kedua lapisan saat gambar kosong.

## Non-Goals
- Gambar utama halaman detail tetap mengikuti rasio asli dengan batas tinggi `70vh` (bukan bagian grid kartu).
- Halaman hasil pencarian, gambar non-berita, proses upload/kompresi, dan skema database tidak diubah.

## Pendekatan
Setiap media berita dibungkus frame seragam `relative aspect-[4/3] overflow-hidden bg-sand` berisi dua lapisan:

1. **Lapisan belakang (dekoratif):** `<img>` dari gambar yang sama, `alt="" aria-hidden="true"`, `object-cover blur-lg scale-110 opacity-80`, mengisi seluruh frame.
2. **Lapisan depan:** `<img>` dari gambar yang sama dengan `alt` semantik, `object-contain`, tampil utuh di tengah frame.

Kedua lapisan berada dalam satu wrapper transform untuk efek hover zoom (`image-zoom` / `group-hover:scale-110`) agar tidak ada tepi blur yang terlihat. Badge kategori, overlay gradient, caption, dan jarak kartu tetap dipertahankan.

## Simetri Kartu
- Grid kartu memakai `items-stretch` dan kartu `h-full flex flex-col` agar tinggi kartu dalam satu baris sama.
- Semua frame media memakai rasio 4:3 yang sama; rasio asli gambar tidak lagi mengubah tinggi kartu.
- Teks konten tetap di area bawah dengan `flex-1`; kartu utama/lead tetap menempatkan konten di samping media dengan rapi.

## Perilaku Placeholder dan Aksesibilitas
- Jika gambar kosong, kedua lapisan memakai placeholder `warm.svg`; lapisan belakang tetap `aria-hidden="true"`.
- Hanya gambar depan yang memiliki `alt` bermakna; gambar belakang dekoratif.
- `loading="lazy"` dipakai pada gambar kartu sekunder (bukan hero/berita utama/detail utama).

## Verifikasi
- Test Django memeriksa: frame 4:3, lapisan depan `object-contain` tanpa crop, lapisan belakang `aria-hidden` + `blur` + `object-cover`, placeholder, grid equal-height, dan lazy loading.
- Playwright desktop/mobile dengan gambar uji 9:16, 4:3, dan 1:1: ukuran kartu sama dalam grid, gambar depan utuh sesuai rasio, area sisi terisi blur, dan tidak ada overflow horizontal.
