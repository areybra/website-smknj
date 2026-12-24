# Jadwal Harian Kelas

## Tujuan
Siswa dan pengunjung bisa melihat jadwal pelajaran per kelas, termasuk hari, jam mulai, jam selesai, mata pelajaran, dan guru. Jadwal hari ini juga tampil di beranda.

## Ruang Lingkup
- Menu Informasi mendapat tautan Jadwal Kelas ke halaman `/jadwal-kelas/`.
- Admin bisa mengelola kelas dan jadwal pelajaran per kelas.
- Halaman jadwal menampilkan pilihan kelas dan hari, dengan default hari ini.
- Beranda menampilkan bagian Jadwal Hari Ini untuk kelas yang dipilih.
- Cache beranda ikut dibersihkan saat data kelas atau jadwal berubah.

## Non-Goals
- Tidak ada fitur presensi, jadwal ujian, atau penilaian.
- Tidak ada impor file jadwal.
- Tidak ada perubahan pada data jurusan, guru, dan mata pelajaran yang sudah ada.

## Pendekatan
Opsi A dipilih: data terstruktur dengan model `Kelas` dan `JadwalPelajaran`.

Opsi B (jadwal sebagai teks atau JSON per kelas) dan opsi C (tampilkan gambar atau PDF) tidak dipilih karena sulit menampilkan jadwal per hari, memvalidasi bentrok, dan menjaga tampilan tetap rapi di HP.

## Data dan Aturan
- `Kelas`: nama, tingkat (X, XI, XII), jurusan, aktif, urutan.
- `JadwalPelajaran`: kelas, hari (Senin sampai Sabtu), jam mulai, jam selesai, mata pelajaran, guru.
- `MataPelajaran` dan `StaffDanGuru` yang sudah ada dipakai ulang.
- Guru yang dipilih harus terpaut dengan mata pelajaran yang dipilih.
- Jam selesai harus setelah jam mulai.
- Jadwal yang beririsan di kelas yang sama pada hari yang sama ditolak.
- Guru yang sama tidak boleh mengajar dua kelas pada rentang waktu yang beririsan di hari yang sama.
- Jadwal bersambung seperti 07:00 sampai 08:00 lalu 08:00 sampai 09:00 tetap diizinkan.
- Kelas nonaktif tidak tampil di halaman publik dan beranda.

## Admin
- Menu Kelas menampilkan daftar kelas dan jadwal inline per kelas.
- Setiap baris jadwal berisi hari, jam mulai, jam selesai, mata pelajaran, dan guru.
- Mata pelajaran memakai pencarian autocomplete.
- Memilih mata pelajaran otomatis menyaring pilihan guru ke guru yang terpaut dengan mata pelajaran tersebut.

## Halaman Publik
- `/jadwal-kelas/` menampilkan pilihan kelas, tab hari dengan default hari ini, lalu daftar jam, mata pelajaran, dan guru.
- Parameter `kelas` dan `hari` yang tidak valid tidak menyebabkan error.
- Jika belum ada kelas atau jadwal, tampil pesan kosong yang jelas.
- Beranda menampilkan bagian Jadwal Hari Ini dengan pilihan kelas, daftar jadwal hari ini, dan tautan ke halaman lengkap.
- Hari dan waktu dihitung memakai zona waktu Asia/Jakarta.
- Data jadwal lengkap disimpan di cache beranda, sedangkan pemilihan kelas dan hari dihitung per request agar pergantian hari tetap benar.

## Verifikasi
- Test model untuk validasi jam, bentrok kelas, bentrok guru, dan jadwal bersambung.
- Test admin untuk pendaftaran kelas dan inline jadwal.
- Test halaman publik untuk filter kelas, filter hari, default hari ini, parameter tidak valid, kelas nonaktif, dan pesan kosong.
- Test beranda untuk jadwal hari ini, ganti kelas lewat parameter, pergantian hari saat cache masih aktif, dan reset cache lewat signal.
- Pemeriksaan browser desktop dan mobile untuk keterbacaan, navigasi kelas dan hari, serta tidak ada overflow horizontal.
