# Tim Redaksi dan Anggota pada Berita

## Tujuan
Berita menampilkan identitas tim redaksi secara dinamis dari database (logo dan nama tim), bukan label statis "Redaksi SMK Nurul Jadid". Di bawah isi berita ditampilkan anggota tim yang mengerjakan berita tersebut di bawah label **"Dikerjakan oleh"**. Setiap anggota dapat diklik untuk membuka modal berisi foto, nama, job, tim, dan deskripsi.

## Ruang Lingkup
- Model `TimRedaksi`: nama, logo, deskripsi, timestamps. Logo mendukung transparansi.
- Model `AnggotaTimRedaksi`: relasi ke `TimRedaksi`, nama, foto, job/peran teks bebas, deskripsi, urutan, aktif, timestamps.
- Relasi berita: FK opsional ke `TimRedaksi` dan M2M ke `AnggotaTimRedaksi`. Admin memvalidasi anggota yang dipilih berasal dari tim yang sama.
- Admin: `TimRedaksiAdmin` dengan inline anggota; form Berita memilih tim dan anggota.
- Detail berita: header menampilkan logo + nama tim (fallback ke label statis bila belum diatur); bagian **"Dikerjakan oleh"** menampilkan anggota aktif; klik membuka `<dialog>` modal.
- Test, migrasi, dan pembaruan dokumentasi.

## Non-Goals
- Tidak membuat halaman publik khusus daftar tim redaksi.
- Tidak menampilkan tim/anggota di kartu daftar berita atau beranda.
- Tidak menambah field media sosial/kontak anggota.
- Tidak mengubah struktur paginasi daftar berita.

## Pendekatan yang Dipilih
Dua model terpisah (`TimRedaksi` dan `AnggotaTimRedaksi`) menghindari duplikasi logo/nama tim di setiap anggota. Berita menyimpan FK tim dan M2M anggota agar tiap berita bisa memilih tim dan anggota yang berbeda; form admin memvalidasi konsistensi keduanya. Halaman detail memakai `<dialog>` dan JS vanilla seperti modal Struktur Sekolah, dengan fallback statis untuk berita lama.

Alternatif yang ditolak: satu tabel anggota dengan logo di setiap baris (duplikasi data dan sulit dikelola); relasi hanya lewat anggota tanpa FK tim (identitas tim tidak dapat ditampilkan untuk berita tanpa anggota).

## Verifikasi
- Test model/relasi/admin: validasi anggota beda tim, inline anggota, halaman admin baru.
- Test tampilan: berita dengan tim menampilkan logo/nama tim dan anggota aktif; label "Dikerjakan oleh"; data modal tersedia; berita tanpa tim memakai fallback statis; anggota nonaktif tidak tampil.
- `manage.py test otak_aplikasi`, `manage.py check`, `makemigrations --check --dry-run`.
- Cek UI desktop/mobile dan interaksi modal.
