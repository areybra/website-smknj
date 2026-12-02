# TASK-021: A11y Medium (15 temuan)

## Brief
Tutup 15 temuan Medium dari `accessibility-auditor.md` (WCAG 2.2 AA). Fokus semantik, state programatik, dan kontras — tanpa mengubah desain visual yang disengaja.

## Files (commit)
- `index.html`: `id="stats-heading"` pindah ke `h2`; progress bar `role="progressbar"` + `aria-valuenow/min/max`; `dl#jurusan-track` (berisi `article`) jadi `div`; dot pagination `aria-current="page"`; live region `#jurusan-status`.
- `berita/berita.html`: `aria-current="page"` filter aktif; badge "Berita Utama" `bg-background-dark text-highlight` (kontras).
- `pengumuman/pengumuman.html`: `aria-current="page"` filter aktif.
- `profil/fasilitas.html`: `dt` = label, `dd` = angka; alt hero placeholder `=""`.
- `layouts/base.html`: hapus `overflow-x-hidden` dari `body` (reflow 400%).
- `berita/detail_berita.html`: heading sidebar `h3`→`h2`, item `h4`→`h3`; ikon dekoratif `aria-hidden`.

## Ditunda (uncommitted by decision)
- `kontak/kontak.html`: skip link (TASK-016), border kontras (TASK-016), dan perbaikan Medium (validasi per-field, `aria-invalid`, `aria-describedby`, CTA `#form-kontak`) sudah di working tree, tetapi hunk bertumpuk dengan perubahan UI sesi lain. Commit menunggu TASK-016.
- `layouts/navbar.html`: focus return search overlay, Escape/focus mobile menu, `aria-expanded` accordion mobile, label ikon sosial. Sama: menunggu TASK-016.

## Evidence

### RED
Audit: 15 Medium terbuka; `task021_check.py` belum ada.

### GREEN
`task021_check.py` → PASS 29/29: semua route 200 tanpa tag literal; marker `stats-heading`, 2 `progressbar`, `jurusan-track` non-`dl`, `jurusan-status`, `aria-current`, badge kontras, `dt` label, alt kosong, `base` tanpa `overflow-x-hidden`, navbar `aria-controls`/label/focus/Escape.

`manage.py test otak_aplikasi` → 10 tests OK, exit 0. `manage.py check` → exit 0.

## Status
[VERIFIED] (inline @conductor; kontak + navbar deferred ke commit TASK-016)
