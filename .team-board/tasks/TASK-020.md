# TASK-020: Sanitizer rich text (keamanan + tampilan)

## Brief
TASK-007 meng-escape seluruh HTML sehingga konten CKEditor tampil sebagai tag mentah. Tambah filter template `rich_text` berbasis `nh3` dengan allowlist, lalu pakai pada 4 field konten penuh. HTML berbahaya dibuang; format aman dipertahankan.

## Files
- requirements.txt (`nh3==0.3.8`)
- otak_aplikasi/templatetags/__init__.py, rich_text.py
- templates: `berita/detail_berita.html`, `pengumuman/detail_pengumuman.html`, `program/jurusan/detail_jurusan.html`, `program/ektrakurikuler/detail_ektrakurikuler.html`, `index.html` (excerpt `striptags`)
- otak_aplikasi/tests.py

## Interfaces
- `rich_text`: `nh3.clean` dengan allowlist tag umum (p, heading, list, table, a, img, figure, code, blockquote), atribut aman, skema `http/https/mailto`, `link_rel="noopener noreferrer"`. Script, event handler, `javascript:` dibuang.
- Excerpt/meta tetap `striptags` (bukan HTML).
- Tidak mengubah model/migrasi.

## Test
- `manage.py test otak_aplikasi` → 10 tests OK (2 test sanitizer).
- Render detail dengan isi `<script>`/`onerror`/`javascript:` → tidak ada di output; `<b>`/`<strong>`/link https tetap.
- `manage.py check` exit 0.

## Evidence

### RED
Sebelum: konten rich text dirender `{{ field }}` → tag ter-escape, tampil sebagai teks; tidak ada sanitizer.

### GREEN
`manage.py test otak_aplikasi` → `Ran 10 tests ... OK`; test sanitizer membuktikan `<script>`, `onclick`, `onerror`, `javascript:` hilang; `<b>`, `<strong>`, link https + `rel` bertahan.

## Status
[VERIFIED] (inline @conductor)
