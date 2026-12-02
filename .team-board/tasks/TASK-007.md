# TASK-007: Hilangkan |safe pada konten yang diedit user (Medium — XSS)

## Brief
6 template menggunakan `|safe` pada RichTextField (konten yang diedit admin/user) → risiko XSS jika isi mengandung script. Hilangkan `|safe` atau ganti dengan sanitasi, sehingga HTML dikomeni secara aman oleh template Django (autoescape).

## Depends
TASK-002

## Files
- otak_aplikasi/templates/pengumuman/detail_pengumuman.html
- otak_aplikasi/templates/berita/detail_berita.html
- otak_aplikasi/templates/pengumuman/pengumuman.html
- otak_aplikasi/templates/index.html
- otak_aplikasi/templates/program/jurusan/detail_jurusan.html
- otak_aplikasi/templates/program/ektrakurikuler/detail_ektrakurikuler.html

## Interfaces
- Setiap `{{ ...|safe }}` pada konten RichTextField diganti tanpa `|safe` (autoescape aktif), atau konten di-sanitasi sebelum disimpan
- `python manage.py check` → exit 0; halaman tetap render tanpa error template

## Test
- `python manage.py check` → exit 0
- Grep konfirmasi tidak ada `|safe` tersisa pada 6 template di atas untuk konten RichTextField

## Evidence

### RED
- `grep -rn '\|safe' otak_aplikasi/templates/` → 11 match pada 6 template:
  - `index.html:83` news.title|safe
  - `index.html:84` news.content|safe
  - `index.html:739` berita.content|striptags|truncatewords|safe
  - `index.html:772` berita.content|striptags|truncatewords|safe
  - `pengumuman/pengumuman.html:109,136,174` deskripsi|safe
  - `pengumuman/detail_pengumuman.html:114` deskripsi|safe
  - `berita/detail_berita.html:135` berita.content|safe
  - `program/ektrakurikuler/detail_ektrakurikuler.html:238` ektra.content|safe
  - `program/jurusan/detail_jurusan.html:297` jurusan.deskripsi_lengkap|safe
- `pip show bleach` → "Package(s) not found: bleach". Tidak ada dependency baru ditambahkan.

### GREEN
- `D:\website-smknj\env\Scripts\python.exe manage.py check` → exit 0 (1 warning pre-existing ckeditor.W001, bukan dari task ini)
- Grep `|safe` pada 6 template → 0 match
- `manage.py shell -c "get_template(...) untuk 6 template"` → `TEMPLATES_OK`, exit 0

## Catatan risiko
Semua 11 `|safe` dihilangkan, autoescape Django aktif penuh. Konsekuensi tampilan: konten CKEditor RichTextField (`berita.content`, `pengumuman.deskripsi`, `jurusan.deskripsi_lengkap`, `ektra.content`) kini tampil sebagai teks dengan tag HTML terlihat sampai ada sanitizer (mis. `bleach`/`nh3`) saat simpan. Ini risiko tampilan, bukan keamanan. Dependency sanitizer sengaja tidak ditambah tanpa izin.

## Status
[READY_FOR_REVIEW]
