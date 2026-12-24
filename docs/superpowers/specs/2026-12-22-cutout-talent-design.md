# Foto Talent Cutout Besar sebagai Objek Pendukung Section

## Tujuan
Menampilkan foto talent cutout (latar transparan) sebagai objek visual pendukung berukuran besar agar section terpilih tidak monoton, bukan deretan thumbnail kecil. Setiap cutout memiliki shape dekoratif dan drop shadow di belakangnya.

## Pendekatan Terpilih
Opsi A — terarah:
- Perbesar cutout di Hero Beranda, dan tampilkan cutout Detail Jurusan di section tersendiri yang terpisah.
- Tambah satu section cutout baru di Beranda: CTA "Mulai Langkahmu".
- Tidak memasang cutout di halaman berita, pengumuman, fasilitas, ekstrakurikuler, profil/struktur, kontak, atau pencarian karena halaman tersebut membutuhkan foto asli/formal.

## Ruang Lingkup

### 1. Hero Beranda (sudah ada)
- Memakai `GaleriFoto` halaman `beranda`, section `hero`, urutan pertama.
- Satu cutout besar di kanan hero melalui `partials/foto_galeri.html` (tanpa frame, `object-contain`), lebar maksimal diperbesar hingga sekitar 520px.
- Bila yang diunggah adalah foto kegiatan biasa, tetap memakai frame seperti sekarang.

### 2. Section Talent Detail Jurusan
- Memakai `GaleriFoto` halaman `jurusan`, section `hero`, maksimal 2 foto per jurusan.
- Deretan thumbnail kecil di bawah gambar laboratorium pada Hero dihapus.
- Maksimal 2 cutout besar format potret 3:4 (maksimal selebar 320px desktop, 280px mobile) ditempatkan di **dua section terpisah** di halaman: `#talent-jurusan-1` (setelah Quick Stats, cutout di kanan) dan `#talent-jurusan-2` (setelah konten utama, cutout di kiri), masing-masing dengan teks pendukung dan tanpa frame.
- Section kedua tidak dirender bila hanya tersedia satu cutout; kedua section tidak dirender bila tidak ada cutout.
- Foto kegiatan biasa tetap memakai frame.

### 3. CTA "Mulai Langkahmu" di Beranda (baru)
- Tambah pilihan section `cta` ("CTA Mulai Langkahmu") untuk `GaleriFoto` halaman `beranda`.
- View beranda mengambil maksimal 2 foto section `cta` berdasarkan `urutan`.
- Template menampilkan maksimal 2 cutout besar (selebar 180–230px, rasio 3:4) di sisi kiri dan kanan diagram kontak pada desktop (`lg` ke atas), menempel ke tepi bawah section; disembunyikan di mobile agar tidak menutupi konten.
- Cutout CTA bersifat dekoratif (`alt=""`, `aria-hidden="true"`, `pointer-events-none`).
- Bila belum ada foto section `cta`, section CTA tampil seperti sekarang tanpa placeholder kosong.

## Bentuk Dekoratif dan Drop Shadow
Semua penempatan cutout memakai `partials/foto_galeri.html` dengan varian `ukuran="besar"` dan `varian` yang berbeda per slot:
- `hero`: oval accent, ring biru kanan, blob highlight kiri; shadow netral `drop-shadow-[0_28px_38px_rgba(15,23,42,0.24)]`.
- `kiri` (CTA kiri): oval accent, kotak membulat miring di kanan, blob highlight kiri; shadow teal bergeser kiri `drop-shadow-[-10px_26px_32px_rgba(0,105,122,0.25)]`.
- `kanan` (CTA kanan): lengkung arch biru, ring highlight kiri, blob accent kanan; shadow biru bergeser kanan `drop-shadow-[10px_26px_32px_rgba(0,71,171,0.25)]`.
- `detail-1`: lengkung arch biru, ring accent kanan, kotak membulat highlight kiri; shadow biru `drop-shadow-[0_26px_30px_rgba(0,71,171,0.24)]`.
- `detail-2`: blob accent miring, ring biru kiri, blob highlight kanan; shadow teal `drop-shadow-[0_26px_30px_rgba(0,105,122,0.24)]`.

Ketentuan umum:
- Di belakang foto ada 3 shape dekoratif proporsional terhadap wadah (`pointer-events-none`, `aria-hidden="true"`).
- Foto berada di atas shape (`relative z-10`) dengan drop shadow yang berbeda arah/warna per varian.
- Foto memakai `object-contain` sehingga tidak terpotong.
- Caption menjadi `alt` pada cutout bermakna; cutout dekoratif memakai `alt=""` dan `aria-hidden="true"`.

## Admin dan Data
- Pilihan section baru `cta` ditambahkan ke `GaleriFoto.Section` dan valid hanya untuk halaman `beranda`.
- Perlu migrasi Django untuk perubahan pilihan field (tidak mengubah struktur tabel data).
- Upload cutout tetap wajib PNG/WebP transparan sesuai validasi model yang sudah ada.
- Cache beranda tetap di-reset oleh signal `GaleriFoto`.

## Verifikasi
- Test Django: cutout Beranda memakai varian besar, shape dekoratif, dan drop shadow; cutout Detail Jurusan tampil besar di dua section terpisah tanpa grid thumbnail kecil di hero; section CTA merender maksimal 2 cutout di desktop dan tidak menampilkan placeholder bila kosong.
- Test regresi: foto non-cutout tetap memakai frame; alur hero Beranda yang ada tetap berjalan.
- Verifikasi visual Playwright desktop dan mobile untuk Beranda, Detail Jurusan, dan CTA: cutout besar terlihat sebagai objek pendukung, shape dan drop shadow terlihat, tidak ada overflow horizontal, cutout CTA tersembunyi di mobile, dan tidak menutupi teks.

## Non-Goals
- Tidak mengubah skema tabel database di luar pilihan field Django.
- Tidak mengubah proses kompresi/upload gambar.
- Tidak menambah cutout di halaman lain di luar tiga lokasi di atas.
