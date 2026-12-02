# Review Log — TASK-003 (Hardening settings & rahasia)

Reviewer: @reviewer
Commit: 2f4999f

## TASK-003
- [REVIEW: spec PASS] Semua requirement terpenuhi (DEBUG=False, ALLOWED_HOSTS spesifik, SECRET_KEY/DB PASSWORD via env tanpa fallback hardcode, local_settings bebas literal secret dan gitignored, production_settings RuntimeError saat env kosong, .gitignore lengkap, manage.py check exit 0).
- [REVIEW: quality PASS] Perubahan minimal, tidak ada kode yang tidak perlu, tidak ada fitur tambahan di luar brief.
- [APPROVED-TASK]

Catatan risiko: produksi membutuhkan env DJANGO_SECRET_KEY dan DJANGO_DB_PASSWORD; jika belum di-set, production_settings gagal import dengan RuntimeError (sengaja, mencegah deploy tanpa secret).

Tidak ada finding. Tidak perlu aksi @coder.

---

# AUDIT FASE 1 — Security fix (Critical + High)

Auditor: @auditor
Tanggal: 2026-12-02
Rujukan: TASK-002 (audit asli), TASK-003, TASK-004, TASK-005

## Status task

| Task | File status | Review | Commit |
|------|-------------|--------|--------|
| TASK-003 hardening settings/rahasia | `[TASK-003 verified]` | `[APPROVED-TASK]` | 2f4999f |
| TASK-004 sanitasi path upload | `[TASK-004 verified]` | approved di `events.jsonl` (baris 6); tag `[APPROVED-TASK]` tidak tertulis di file task — gap dokumentasi, bukan gap kode | be65af2 |
| TASK-005 unduhan file + form kontak | `[TASK-005 verified]` | `[APPROVED-TASK]` | 573a8d3 |

## Cek ulang kode oleh auditor (bukan hanya bukti task)

- `web_smknj/settings.py` L24 `SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')` tanpa fallback; L27 `DEBUG = False`; L29 `ALLOWED_HOSTS = ['localhost', '127.0.0.1']`; L88 `'PASSWORD': os.environ.get('DJANGO_DB_PASSWORD')`.
- `web_smknj/local_settings.py` L5 hanya `os.environ.get('DJANGO_SECRET_KEY')`; tidak ada literal `radjawali2009!`.
- `web_smknj/production_settings.py` L5-7 dan L26-33 wajib env + `RuntimeError`; tidak ada default `''`.
- `.gitignore` mencakup `local_settings.py`, `deploy.env`, `.env`, `/media/`, `/staticfiles/`.
- `otak_aplikasi/models.py` L287-292: `os.path.basename` + regex `[^A-Za-z0-9._-]` + guard `.`/`..`; hasil tetap di bawah `pengumuman/files/`.
- `otak_aplikasi/views.py` L142-146: `os.path.realpath` dibandingkan `MEDIA_ROOT`; L163-167 `except Http404: raise` lalu pesan generik tanpa `str(e)`; L339-342 filter `\r\n` untuk nama/email/telepon/subjek sebelum L349.
- `git log`: commit 2f4999f, be65af2, 573a8d3 ada di HEAD.

## Coverage audit asli (TASK-002)

Per temuan:

| Severity | Total | Selesai | Sisa |
|----------|-------|---------|------|
| Critical | 2 | 2 (TASK-003 secret hardcode, TASK-004 path traversal upload) | 0 |
| High | 8 | 7 (TASK-003: DEBUG, ALLOWED_HOSTS, SECRET_KEY fallback, DB PASSWORD settings, DB PASSWORD production; TASK-005: path unduhan, CRLF kontak) | 1 (urls.py:31 media serve) |
| Medium | 8 | 0 | 8 (6 template `\|safe`, HTTPS opt-in, urutan middleware) |
| Low | 5 | 1 parsial (pesan generik unduhan via TASK-005) | 4 (fail_silently, inline admin, SESSION_ENGINE cached_db, enumerasi file_id) |

Catatan: brief menyebut "High 3/8" pada level task (3 task ditutup). Per temuan High, angka sebenarnya 7/8 karena TASK-003 menutup 5 temuan High dan TASK-005 menutup 2. Sisa tetap 1 High, sama dengan rencana TASK-006.

## Temuan tersisa (finding report)

[FINDING: High] web_smknj/urls.py:31 — `re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})` menyajikan seluruh MEDIA_ROOT tanpa kontrol akses dan tetap aktif saat DEBUG=False; lampiran `pengumuman/files/` dapat diunduh langsung tanpa otorisasi, melewati validasi TASK-005 — TASK-006 (ready, belum dikerjakan)

[FINDING: Medium] 6 template `|safe` pada RichTextField — `pengumuman/detail_pengumuman.html:114`, `berita/detail_berita.html:135`, `pengumuman/pengumuman.html:109,136,174`, `index.html:83,84,739,772`, `program/jurusan/detail_jurusan.html:297`, `program/ektrakurikuler/detail_ektrakurikuler.html:238` (11 titik, terverifikasi grep) — XSS bila konten admin berisi script — TASK-007 (ready, belum dikerjakan)

[FINDING: Medium] web_smknj/production_settings.py:39-45 — HTTPS enforcing opt-in, bukan default produksi — belum ada task

[FINDING: Medium] web_smknj/production_settings.py:35 — `MIDDLEWARE.insert(1, WhiteNoiseMiddleware)` menaruh WhiteNoise sebelum `SecurityMiddleware` — belum ada task

[FINDING: Low] otak_aplikasi/views.py:369 — `email_msg.send(fail_silently=False)` tanpa penanganan SMTP exception spesifik — belum ada task

[FINDING: Low] otak_aplikasi/admin.py:40-45 — inline FilePengumuman tanpa filter akses seperti `pengumumanAdmin.get_queryset` — belum ada task

[FINDING: Low] web_smknj/settings.py:147 — `SESSION_ENGINE=cached_db` berbagi cache — belum ada task

[FINDING: Low] otak_aplikasi/urls.py:17 — `<int:file_id>` enumerable; otorisasi per file belum ada (validasi path TASK-005 hanya mencegah traversal, bukan otorisasi) — belum ada task

## Pre-flight role audit (specialist)

- security-privacy: relevan (auth/akses file, rahasia, XSS). Belum dijalankan pada fase ini; bukti yang diagregasi berasal dari @reviewer + @verifier + cek ulang auditor.
- qa-engineer: relevan (regresi upload/download/kontak). Belum dijalankan.
- accessibility-auditor: tidak relevan untuk TASK-003/004/005 — ketiganya backend, tidak mengubah markup/template. Akan relevan saat TASK-007 menyentuh template.
- Auditor berjalan di depth 1 sehingga tidak melakukan nested dispatch. Conductor perlu mengirim `security-privacy` + `qa-engineer` paralel sebelum rilis produksi.

## Kesimpulan

AUDIT FASE 1: 2 Critical + 3 High-task clean (VERIFIED). Sisa: 1 High (TASK-006 media serve) + Medium/Low (TASK-007 XSS dll) dijadwalkan wave berikutnya.

Fase 1 dinyatakan `[AUDIT_CLEAN]` hanya untuk lingkup Critical + High yang sudah di-fix (TASK-003, TASK-004, TASK-005). Audit keseluruhan BELUM clean: TASK-006 dan TASK-007 masih `ready`, dan 2 Medium + 4 Low belum punya task (usul: TASK-008 untuk sisa Medium/Low).

---

# Review TASK-006 — batasi akses media

Reviewer: @reviewer
Commit: dae86c5 (`web_smknj/urls.py`, 13 insertions)

## Hasil

- [REVIEW: spec FAIL] `serve_media` memblokir path kanonik (`/media/pengumuman/files/...` → 404) dan berkas publik tetap 200, `manage.py check` exit 0. Tetapi blokir bisa dilewati di Windows: `/media/pengumuman/files./1433393_720.jpg` → 200 dengan 57772 byte (ukuran file asli) dan `/media/pengumuman\files\1433393_720.jpg` → 200. `posixpath.normpath` tidak membuang trailing dot/space dan tidak menganggap `\` sebagai separator, sedangkan Windows filesystem menerimanya.
- [REVIEW: quality PASS] Minimal, satu fungsi, tanpa dependency baru, pesan error generik. Kelemahan ada pada cakupan normalisasi, bukan struktur.

## Finding

[FINDING: High] web_smknj/urls.py:29-32 — cek prefix string lolos varian Windows (`files./`, `files /`, `pengumuman\files\`) dan tidak menutup symlink — perbaikan: resolusi filesystem dengan `safe_join` + `os.path.realpath`, bandingkan terhadap realpath `MEDIA_ROOT/pengumuman/files`, tangkap `SuspiciousFileOperation` → `Http404`; tambah probe 3 varian.

## Catatan

- Symlink publik → folder sensitif: belum ada symlink di `media/`, belum load-bearing; perbaikan realpath di atas sekaligus menutupnya.
- `download_pengumuman_file` tanpa otorisasi: sudah tercatat Low di log ini (L70), di luar scope TASK-006.

## Bukti reviewer

- `D:\website-smknj\env\Scripts\python.exe manage.py check` → exit 0, 1 warning lama `ckeditor.W001`.
- `D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\task006_probe.py` → 12 varian path; 2 varian 200.
- `C:\Users\445\AppData\Local\Temp\task006_probe2.py` → konfirmasi 200 berisi byte file sensitif (57772 = real size).

Status: `[NEXT: @coder]`.

---

# Wave 2 — TASK-007 review (XSS `|safe`)

Task: hilangkan `|safe` pada konten RichTextField di 6 template. Commit `8a9091f`. Reviewer: @reviewer.

- `[REVIEW: spec PASS]` 11 `|safe` hilang, grep 0 match; `manage.py check` exit 0; `get_template` 6/6 OK; tidak ada dependency baru (bleach/nh3 absen).
- `[REVIEW: quality PASS]` Escape diverifikasi independen (`<script>` → `&lt;script&gt;`; `striptags` membuang tag; `|safe` tetap merender HTML mentah). Struktur template utuh.
- `[APPROVED-TASK]` untuk perubahan keamanan. Konsekuensi tampilan (tag HTML terlihat sampai ada sanitizer saat simpan) diterima sebagai risiko tampilan, bukan keamanan.

Finding terbuka (non-blocking untuk fix XSS):

- `[FINDING: Medium]` `.team-board/tasks/TASK-007.md` — commit menimpa spec TASK-007 lama (portrait 4:6 + pagination server-side). Spec lama masih ada di `8a9091f^`; perlu diterbitkan ulang dengan ID baru oleh @architect.
- `[FINDING: Medium]` 6 template — ±160/173 baris tambahan commit adalah perubahan UI/a11y dari sesi lain yang belum di-commit (heading, spacing, safe-area, section "Identitas Sekolah", JS pagination). Tidak ada perubahan berbahaya; commit tidak reviewable sebagai satu unit. Ke depan: `git add -p`.
- `[FINDING: Low]` `index.html:84` — excerpt `news.content` tanpa `striptags`, tag mentah terlihat; samakan dengan `index.html:739,772`.
- `[FINDING: Low]` `index.html:106-130` — section baru hardcode klaim "Akreditasi Unggul"; konten di luar scope, belum diverifikasi.

Catatan papan: `.team-board/tasks/TASK-008.md` terhapus di worktree dan `layouts/pagination.html` masih untracked — indikasi sesi lain memakai papan yang sama. Perlu keputusan @architect soal penomoran task.

Sisa audit Medium setelah task ini: HTTPS opt-in, urutan middleware WhiteNoise. High tersisa: `web_smknj/urls.py:31` media serve (TASK-006).

---

# Review TASK-006 fix round 1 — media sensitif

Task: `.team-board/tasks/TASK-006.md`. Fix commit `095dac3` (diff `dae86c5..095dac3`, `web_smknj/urls.py`, +14/−3). Reviewer: @reviewer.

- `[REVIEW: spec PASS]` Bypass High tertutup: `safe_join` + `os.path.realpath` vs `realpath(MEDIA_ROOT/pengumuman/files)`, `SuspiciousFileOperation` → 404 generik. Probe independen 19 varian (`files./`, `files /`, backslash, mixed sep, dot-segment, `//`, `/./`, uppercase, `%2F`, `%2E`, dir tanpa slash, `files.`, escape ke `settings.py`/`win.ini`) → semua 404; symlink di `news/images/` → file sensitif → 404; tidak ada 200 berisi byte sensitif. Publik 200 (`news` jpg/png, `staff_dan_guru` png). Path hostile (`<`, `|`, `?`, `*`, `%00`, 400 char, unicode, `CON`) → 404, tanpa 500. `manage.py check` exit 0 (warning lama `ckeditor.W001`). RED/GREEN coder cocok dengan command task.
- `[REVIEW: quality FAIL]` Fix minimal dan tepat, tetapi memutus jalur sah: `detail_pengumuman.html:137,140` masih memakai `file_obj.file.url` → `/media/pengumuman/files/...` sekarang 404 (regresi sejak `dae86c5`, terlewat di review pertama). Halaman daftar sudah benar memakai `download_pengumuman_file`.

[FINDING: High] otak_aplikasi/templates/pengumuman/detail_pengumuman.html:137,140 — anchor preview/download memakai `file_obj.file.url` yang kini 404 — ganti dengan `{% url 'download_pengumuman_file' file_obj.id %}`, lalu buktikan kedua href + 200 pada file yang ada.

Status: `[NEXT: @coder]`. Catatan: `safe_join` API privat (aman, dipakai `django.views.static.serve`); unduhan tanpa otorisasi tetap Low lama L70; hardlink di luar model ancaman.

---

# Review TASK-006 fix round 2 (final) � tautan lampiran pengumuman

Task: `.team-board/tasks/TASK-006.md`. Fix commit `c34f0a4` (1 file, +2/-2, `otak_aplikasi/templates/pengumuman/detail_pengumuman.html`). Reviewer: @reviewer.

- `[REVIEW: spec PASS]` Dua anchor (baris 137, 140) kini `{% url 'download_pengumuman_file' file_obj.id %}`; `target="_blank"` dan `download` dipertahankan. Grep `file\.url|pengumuman/files` di templates ? 0 match. Render `get_template` dengan 2 lampiran stub (`DEBUG=False`) ? 4 href, semuanya `/pengumuman/download/{7,9}/`, 0 href `/media/`. `reverse` cocok. View ? 200 dengan model stub (MySQL lokal mati). `manage.py check` exit 0 (warning lama `ckeditor.W001`). RED/GREEN coder cocok dengan command.
- `[REVIEW: quality PASS]` Minimal 2 baris, tanpa dependency/logika baru, pola sama dengan halaman daftar (`pengumuman.html:267`). Tidak ada regresi baru. Commit hanya menyentuh template pengumuman.
- `[APPROVED-TASK]`

Catatan non-blocking: unduhan tetap tanpa otorisasi (Low lama L70) � perlu task terpisah bila perlu pembatasan per peran. Endpoint diuji dengan model stub karena MySQL lokal tidak aktif; view tidak berubah di commit ini.

---

# AUDIT FINAL — penutupan security fix TASK-003 … TASK-007

Auditor: @auditor
Tanggal: 2026-12-02
Rujukan: TASK-002 (audit asli, 23 temuan), TASK-003 … TASK-007
HEAD: `c34f0a4`

## 1. Gate per task

| Task | Commit | File task | Review | Verifier |
|------|--------|-----------|--------|----------|
| TASK-003 settings & rahasia | 2f4999f | `[TASK-003 verified]` | `[APPROVED-TASK]` | verified |
| TASK-004 sanitasi path upload | be65af2 | `[TASK-004 verified]` | approved di `events.jsonl` baris 6; tag `[APPROVED-TASK]` tidak ada di file — gap dokumentasi, bukan gap kode | verified |
| TASK-005 unduhan + kontak | 573a8d3 | `[TASK-005 verified]` | `[APPROVED-TASK]` | verified |
| TASK-006 batasi akses media | dae86c5 → 095dac3 → **c34f0a4** | `[TASK-006 verified]` | `[APPROVED-TASK]` (final) | verified |
| TASK-007 hilangkan `\|safe` | 8a9091f | `[TASK-007 verified]` | `[APPROVED-TASK]` | verified |

Semua 5 task lolos gate review + verifikasi. TASK-006 butuh 2 fix round (bypass trailing-dot, lalu regresi anchor); keduanya tertutup.

## 2. Cek ulang independen oleh auditor (bukan hanya bukti task)

- `manage.py check` → exit 0, 1 warning lama `ckeditor.W001`.
- `web_smknj/settings.py`: L24 `SECRET_KEY` via env tanpa fallback; L27 `DEBUG = False`; L29 `ALLOWED_HOSTS = ['localhost', '127.0.0.1']`.
- `web_smknj/production_settings.py`: L5-7 dan L32-33 `RuntimeError` saat env kosong; tidak ada default `''`.
- `web_smknj/urls.py`: L23-25 `SuspiciousFileOperation` + `safe_join`; L28-29 `SENSITIVE_MEDIA_DIR`; L33-43 `realpath` + prefix check → 404; L53 route hanya ke `serve_media`.
- `otak_aplikasi/models.py` L287-289: `basename` + regex `[^A-Za-z0-9._-]`.
- `otak_aplikasi/views.py`: L142-146 validasi `realpath` vs `MEDIA_ROOT`; L163-167 `except Http404: raise` + pesan generik tanpa `str(e)`; L339-342 filter `\r\n`.
- Grep `|safe` seluruh `*.html` repo (di luar `env/`) → 0 match.
- `git log`: 2f4999f, be65af2, 573a8d3, dae86c5, 095dac3, 8a9091f, c34f0a4 semua ada di HEAD.

## 3. Coverage final per severity

| Severity | Total (TASK-002) | Clean | Sisa | Status |
|----------|------------------|-------|------|--------|
| Critical | 2 | 2 | 0 | 100% |
| High | 8 | 8 | 0 | 100% |
| Medium | 8 | 6 | 2 | 75% |
| Low | 5 | 1 | 4 | 20% |
| **Total** | **23** | **17** | **6** | 74% |

Mapping per temuan:

- Critical 2/2 — TASK-003 (secret hardcode `local_settings.py:2,9`), TASK-004 (`models.py:286-287` path traversal).
- High 8/8 — TASK-003 menutup 5 (`settings.py:27` DEBUG, `settings.py:29` ALLOWED_HOSTS, `settings.py:24` SECRET_KEY fallback, `settings.py:88` DB PASSWORD, `production_settings.py:26` DB PASSWORD); TASK-005 menutup 2 (`views.py:137-157` path unduhan, `views.py:339-365` CRLF kontak); TASK-006 menutup 1 (`urls.py:31` media serve).
- Medium 6/8 — TASK-007 menutup 6 temuan XSS `|safe` (11 titik, 6 file template). Sisa 2: HTTPS opt-in, urutan middleware WhiteNoise.
- Low 1/5 — TASK-005 menutup kebocoran `str(e)` (`views.py:142-157`). Sisa 4: `fail_silently`, inline admin, `SESSION_ENGINE=cached_db`, enumerasi + otorisasi `file_id`.

## 4. Temuan tersisa — DEFERRAL EKSPLISIT (bukan clean)

Temuan lama, belum bertask:

- [FINDING: Medium] `web_smknj/production_settings.py:42-48` — HTTPS enforcing masih opt-in (`if os.environ.get("DJANGO_HTTPS") == "1"`). Tanpa env itu, produksi berjalan HTTP tanpa HSTS/cookie secure. Perbaikan: aktifkan default produksi, sediakan escape hatch eksplisit untuk dev. Usul: TASK-008.
- [FINDING: Medium] `web_smknj/production_settings.py:35` — `MIDDLEWARE.insert(1, WhiteNoiseMiddleware)` menaruh WhiteNoise sebelum `SecurityMiddleware`. Header keamanan tidak menutup response static. Perbaikan: sisipkan setelah `SecurityMiddleware`, bukan di indeks 1. Usul: TASK-008.
- [FINDING: Low] `otak_aplikasi/views.py:375` — `email_msg.send(fail_silently=False)` tanpa penanganan SMTP exception spesifik; traceback berpotensi bocor ke response. Usul: TASK-009.
- [FINDING: Low] `otak_aplikasi/admin.py:40-45` — inline `FilePengumuman` tanpa filter akses setara `pengumumanAdmin.get_queryset`; non-superuser bisa melihat lampiran. Usul: TASK-009.
- [FINDING: Low] `web_smknj/settings.py:147` — `SESSION_ENGINE = cached_db` berbagi cache aplikasi. Usul: TASK-009.
- [FINDING: Low] `otak_aplikasi/urls.py:17` — `<int:file_id>` enumerable dan belum ada otorisasi per file; TASK-005 hanya memvalidasi path, bukan hak akses. Usul: TASK-009.

Temuan baru dari review/verifikasi wave 2:

- [FINDING: Medium] `requirements.txt` / dependency `django-ckeditor` 4.22.1 — EOL, `ckeditor.W001` menyatakan ada isu keamanan tak tertambal. Dampak XSS tersimpan sudah ditekan TASK-007 (output di-escape), jadi bukan lagi jalur XSS publik; sisanya permukaan admin. Perbaikan: migrasi ke CKEditor 5 atau CKEditor 4 LTS berlisensi. Usul: TASK-008 (keputusan lisensi = keputusan pemilik produk).
- [FINDING: Medium] `8a9091f` — ±160/173 baris commit adalah perubahan UI/a11y dari sesi lain, bukan scope keamanan. Tidak ada perubahan berbahaya, tetapi commit tidak reviewable sebagai satu unit. Tindakan proses: `git add -p` ke depan; tidak perlu fix kode.
- [FINDING: Medium] `.team-board/tasks/TASK-007.md` — commit menimpa spec lama (portrait 4:6 + pagination server-side). Spec lama masih di `8a9091f^`. Perlu diterbitkan ulang dengan ID baru oleh @architect. Tindakan papan, bukan kode.
- [FINDING: Low] `otak_aplikasi/templates/index.html:84` — `news.content` tanpa `striptags`, tag mentah tampil. Samakan dengan `index.html:739,772`. Usul: TASK-009.
- [FINDING: Low] `otak_aplikasi/templates/index.html:106-130` — section "Identitas Sekolah" hardcode klaim "Akreditasi Unggul"/"Mitra Industri" yang belum diverifikasi. Konfirmasi pemilik konten. Usul: TASK-009 (konten).

## 5. Pre-flight role audit (specialist)

- `security-privacy`: relevan dan BELUM dijalankan. Semua bukti fase ini berasal dari @reviewer + @verifier + cek ulang auditor. Wajib dispatch sebelum rilis produksi — rekomendasi, bukan blokir audit fase ini.
- `qa-engineer`: relevan dan BELUM dijalankan. Perlu regresi upload → unduh → kontak → media, plus probe bypass path. Wajib dispatch sebelum rilis produksi.
- `accessibility-auditor`: sekarang relevan. TASK-007 menyentuh 6 template dan `8a9091f` memuat perubahan heading/spacing/safe-area. Tidak ada klaim a11y pada audit ini. Perlu dispatch paralel dengan dua specialist di atas.
- Auditor berjalan di depth 1, tidak melakukan nested dispatch. @conductor mengirim ketiga specialist dalam satu respons agar paralel.

## 6. Kesimpulan

`[AUDIT_CLEAN]` untuk lingkup **Critical 2/2 + High 8/8 + Medium XSS 6/6** — semuanya sudah di-fix, direview, dan diverifikasi dengan bukti baru. Tidak ada Critical/High terbuka.

Audit keseluruhan BELUM clean. 6 temuan lama (2 Medium + 4 Low) + 1 Medium dependency + 2 Medium proses/papan + 2 Low baru di-defer eksplisit ke TASK-008 (Medium) dan TASK-009 (Low). Rilis produksi tetap butuh dispatch `security-privacy` + `qa-engineer` + `accessibility-auditor`.

Rekomendasi urutan: TASK-008 (HTTPS default, urutan middleware, keputusan CKEditor) → TASK-009 (4 Low + 2 Low baru) → specialist → rilis.

---

# Review TASK-009 — Low aman & terisolasi

Task: `.team-board/tasks/TASK-009.md`. Commit `b16916e` (3 file kode + file task; `index.html` tidak tersentuh). Reviewer: @reviewer.

- `[REVIEW: spec PASS]` Tiga requirement tepat:
  - `views.py`: `logger = logging.getLogger(__name__)`; blok `except Exception:` memanggil `logger.exception('Gagal mengirim email formulir kontak')` — string statis, tanpa nama/email/telepon/isi pesan; `except Exception` tanpa `as e` (tidak ada unused); pesan user generik; `email_msg.send(fail_silently=False)` tetap.
  - `admin.py`: `FilePengumumanInline.get_queryset` filter `pengumuman__penting=True` hanya bila `not request.user.is_superuser`; superuser tanpa filter — selaras dengan `pengumumanAdmin.get_queryset` (`penting=True`).
  - `settings.py`: `SESSION_ENGINE = 'django.contrib.sessions.backends.db'`.
- `[REVIEW: quality PASS]` Diff minimal, satu pola yang sudah ada di codebase; tanpa dependency baru; komentar menjelaskan alasan non-sensitif pada blok log.
- `[APPROVED-TASK]`

Bukti reviewer (independen, dijalankan ulang):

```
D:\website-smknj\env\Scripts\python.exe C:\Users\445\AppData\Local\Temp\opencode\task009_check.py
PASS SESSION_ENGINE=db
PASS inline non-superuser filter penting
PASS inline superuser tanpa filter
PASS email gagal -> 200 + logger.exception + pesan generik
PASS log email tanpa data sensitif
RESULT: GREEN (semua lolos)
EXIT=0
```

```
D:\website-smknj\env\Scripts\python.exe manage.py check
System check identified 1 issue (0 silenced).   # WARN ckeditor.W001 lama
EXIT=0
```

- `git show --stat b16916e` → `.team-board/tasks/TASK-009.md`, `otak_aplikasi/admin.py`, `otak_aplikasi/views.py`, `web_smknj/settings.py` saja.
- `git diff b16916e^ b16916e -- index.html` → kosong (index.html tidak disentuh).
- Skrip cek berisi assert nyata: `SESSION_ENGINE == db`; `'penting' in sql` (non-superuser) vs `'penting' not in sql` (superuser); `EmailMessage.send` di-mock raise → 200 + `assert_called_once_with(fail_silently=False)` + `logger.exception` terpanggil + pesan tanpa `smtp down`/`Traceback`; log tidak memuat `NamaRahasia009`/`rahasia009@example.test`/`IsiPesanRahasia009`/`0800000009`.

Tidak ada finding Critical/High/Medium. Catatan non-blocking: `task009_check.py:84` memakai ekspresi tuple (`m_exception.assert_called_once(), '...'`) sehingga pesan assert tidak terpakai — temp script, bukan kode produk.

Status: `[NEXT: @verifier]`.
---

# Verifikasi Independen TASK-009 — Low aman & terisolasi

Task: `.team-board/tasks/TASK-009.md`. Commit `b16916e`. Verifier: @verifier. Semua command dijalankan penuh dan baru; skrip verifikasi terpisah dari skrip @coder.

- `[EVIDENCE: FULL]` `git show --stat b16916e` → exit 0 → 4 file (`TASK-009.md`, `admin.py`, `views.py`, `settings.py`); `index.html` tidak ada.
- `[EVIDENCE: FULL]` `manage.py check` → exit 0 → 1 warning lama `ckeditor.W001`.
- `[EVIDENCE: FULL]` `task009_check.py` → exit 0 → 5 PASS, `RESULT: GREEN (semua lolos)`. Isi dibaca: assert nyata untuk session engine, filter inline, jalur error email, dan isi log.
- `[EVIDENCE: FULL]` `task009_verify_independent.py` → exit 0 → 7 PASS:
  - email gagal → 200 + pesan generik + `logger.exception` sekali (argumen statis) + log tanpa nama/email/telepon/isi/subjek;
  - inline non-superuser → filter `pengumuman__penting=True` (param `True`), superuser tanpa `WHERE`;
  - `settings.SESSION_ENGINE == 'django.contrib.sessions.backends.db'`;
  - AST: `fail_silently=False` literal pada `.send()`;
  - jalur sukses tetap `messages.success` + `send(fail_silently=False)`.

Catatan non-blocking: dua kegagalan awal pada skrip verifier sendiri (render nyata memicu MySQL; mock `has_perm=False` memicu `queryset.none()`), bukan defect kode. Tidak ada finding Critical/High/Medium/Low pada kode produk.

Status: `[TASK-009 verified]` → `[NEXT: @auditor]`.

---

# Review TASK-008 — HTTPS default + urutan middleware produksi

Reviewer: @reviewer. Commit `a482225`. Venv `D:\website-smknj\env\Scripts\python.exe`.

[REVIEW: spec PASS]
[REVIEW: quality PASS]

- `git show --stat a482225` → hanya `.team-board/tasks/TASK-008.md` + `web_smknj/production_settings.py`. `git diff a482225 HEAD -- web_smknj/production_settings.py` kosong.
- `task008_check.py` (skrip coder) dijalankan ulang → `RESULT: PASS (0 failing check(s))`, EXIT=0. Isi dibaca: assert nyata via subprocess import + snapshot JSON.
- Skrip reviewer terpisah `task008_reviewer_check.py` → 8 PASS: absent/`1`/`true`/`garbage`/`''` → HTTPS on (HSTS 31536000, include subdomains, preload); `0` → semua off; WhiteNoise tepat satu dan tepat setelah SecurityMiddleware, tetap begitu setelah reload; RuntimeError untuk masing-masing env wajib yang hilang. EXIT=0.
- RED direproduksi dari worktree `a482225^`: keenam atribut HTTPS `<missing>`, cocok dengan blok RED task.
- `manage.py check` → no issues, EXIT=0. (Warning `ckeditor.W001` di task hilang setelah commit `8f9a148`, bukan regresi.)

Finding:
- [FINDING: Medium][DEFERRED] `web_smknj/production_settings.py` — `SECURE_SSL_REDIRECT` default True tanpa `SECURE_PROXY_SSL_HEADER`: di belakang reverse proxy TLS, `request.is_secure()` False → 301 loop; README menyebut Waitress HTTP polos port 8000. Fix follow-up: opt-in `DJANGO_BEHIND_TLS_PROXY=1` → `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`. Non-blocking, di luar interface TASK-008.
- [FINDING: Low][OUT-OF-SCOPE] `web_smknj/production_settings.py:43` — `STATICFILES_STORAGE` deprecated di Django 4.2.11; baris lama, tidak disentuh.

Status: `[NEXT: @verifier]`.


---

# Review TASK-008 - konfirmasi ulang (independent re-run)

Reviewer: @reviewer. Commit `a482225`, HEAD `ab33887`. Bukti diambil baru pada sesi ini, bukan salinan entri di atas.

- [EVIDENCE: FULL] `git show --stat a482225` -> tepat 2 file: `.team-board/tasks/TASK-008.md`, `web_smknj/production_settings.py`. `git diff a482225 HEAD -- web_smknj/production_settings.py` kosong.
- [EVIDENCE: FULL] `task008_check.py` -> `RESULT: PASS (0 failing check(s))`, EXIT=0. Isi dibaca: 16 assert nyata via subprocess import + snapshot JSON, plus kasus RuntimeError tanpa env.
- [EVIDENCE: FULL] Skrip reviewer sendiri `task008_rv_extra.py` (tidak memakai skrip coder) -> absent/`1`/`true`/`garbage`/`''` = HTTPS on (HSTS 31536000, include subdomains, preload); `0` = semua off (HSTS 0); WhiteNoise tepat 1 dan tepat setelah SecurityMiddleware di semua kasus, tetap begitu setelah `importlib.reload()`; `DJANGO_SECRET_KEY` hilang dan `DJANGO_DB_PASSWORD` hilang masing-masing `RuntimeError` exit=1. EXIT=0.
- [EVIDENCE: FULL] `manage.py check` -> `System check identified no issues (0 silenced).`, EXIT=0. Warning `ckeditor.W001` yang dicatat di task tidak tereproduksi di HEAD; bukan dari diff task ini (diff hanya settings + task file).

Verdict tetap: [REVIEW: spec PASS] [REVIEW: quality PASS]. Finding tidak berubah: Medium deferred (redirect loop tanpa `SECURE_PROXY_SSL_HEADER`), Low out-of-scope (STATICFILES_STORAGE deprecated).

Catatan non-blocking: entri log sebelumnya rusak encoding (mojibake `->`/quote). Entri baru ini ASCII agar aman.

Status: `[NEXT: @verifier]`.

---

# Verifikasi independen TASK-008 (@verifier)

Verifier: commit `a482225`, HEAD `ab33887`. Semua command dijalankan ulang baru; klaim reviewer/coder tidak dipakai.

- [EVIDENCE: FULL] `git show --stat a482225` -> exit 0 -> tepat 2 file: `.team-board/tasks/TASK-008.md`, `web_smknj/production_settings.py`.
- [EVIDENCE: FULL] `manage.py check` -> exit 0 -> `System check identified no issues (0 silenced).`
- [EVIDENCE: FULL] `task008_check.py` (skrip coder) -> exit 0 -> `RESULT: PASS (0 failing check(s))`. Isi dibaca: assert nyata via subprocess import + snapshot JSON.
- [EVIDENCE: FULL] Skrip verifier sendiri `task008_verifier_independent.py` -> exit 0 -> `RESULT: PASS (0 failing check(s))`. absent/`1`/`true`/`garbage`/`""` = HTTPS on lengkap (redirect, 2 cookie secure, HSTS 31536000, include subdomains, preload); `0` = keenam atribut off; WhiteNoise tepat 1 dan index == Security+1 pada import pertama dan setelah 3x reload, panjang MIDDLEWARE tetap 8; `DJANGO_SECRET_KEY`/`DJANGO_DB_PASSWORD` hilang atau string kosong = RuntimeError exit=1.
- [EVIDENCE: FULL] `settings.py` tidak berubah: blob `a482225^` == `a482225` == `a77f3d0f432d26be5e022b1380768190601ef2ba`; `git diff a482225 -- web_smknj/production_settings.py` kosong.

Verdict: [VERIFIED] [TASK-008 verified]. Finding reviewer tetap berlaku sebagai follow-up non-blocking (Medium: `SECURE_PROXY_SSL_HEADER` untuk deploy di belakang TLS proxy; Low: `STATICFILES_STORAGE` deprecated).

Status: `[NEXT: @auditor]`.

---

# Review TASK-010

Reviewer: @reviewer. Commit `8f9a148`, fix `ab33887`, HEAD `ab33887`. Bukti diambil baru pada sesi ini.

- [EVIDENCE: FULL] `git show --stat 8f9a148 ab33887` -> hanya file scope (requirements, settings, urls, storage, models, migrasi 0011, task file). `git diff --name-only 8f9a148^ ab33887 -- "*.html"` kosong; diff `otak_aplikasi/migrations/` hanya 0011 (0001-0010 utuh).
- [EVIDENCE: FULL] `task010_check.py` -> EXIT=0 -> `SUMMARY: 9/9 passed` (isi dibaca; 9 cek nyata).
- [EVIDENCE: FULL] `manage.py check` -> EXIT=0 -> `System check identified no issues (0 silenced).` tanpa `ckeditor.W001`; `makemigrations --check --dry-run` -> EXIT=0 -> `No changes detected`.
- [EVIDENCE: FULL] Probe reviewer: anon upload 403, staff 200, SVG 400 (allow_all False efektif), file di `media/uploads/`. Tetapi respons URL `/media/probe.png` -> GET 404, sedangkan `/media/uploads/probe.png` -> 200. `storage.url('probe.png')` = `/media/probe.png`.
- [EVIDENCE: FULL] `sqlmigrate otak_aplikasi 0011` -> rebuild tabel (perilaku SQLite), tipe kolom tetap `text`; tidak ada perubahan skema nyata.
- [EVIDENCE: FULL] Grep repo: 0 match `RichTextField`/`ckeditor_uploader`/`ckeditor.fields` di luar `migrations/0001_initial.py`; 0 match `ckeditor` di templates.

Verdict: [REVIEW: spec PASS] [REVIEW: quality FAIL].

Finding: High `web_smknj/storage.py` � `base_url` tidak di-override, `storage.url()` mengarah ke `/media/<name>` padahal file di `/media/uploads/<name>` -> `imageUpload` menghasilkan gambar 404. Fix: `kwargs.setdefault('base_url', settings.MEDIA_URL.rstrip('/') + '/uploads/')`. Low: README.md:72 stale; `width` bukan kunci config CKEditor 5; skrip cek tidak menguji URL upload.

Status: `[NEXT: @coder]`.

---

# Review TASK-010 - fix round

Reviewer: @reviewer. Fix High `717771f` di atas `8f9a148` + `ab33887`. HEAD `717771f`. Bukti baru, termasuk reproduksi independen dengan skrip reviewer sendiri.

- [EVIDENCE: FULL] `git show --stat 717771f` -> 2 file: `web_smknj/storage.py`, `.team-board/tasks/TASK-010.md`. `git diff --name-only 8f9a148^ 717771f -- "*.html" otak_aplikasi/templates` -> kosong (tidak ada regresi template).
- [EVIDENCE: FULL] `web_smknj/storage.py`: `location` absolut (`D:\website-smknj\media\uploads`), `base_url = settings.MEDIA_URL.rstrip('/') + '/uploads/'`, keduanya lewat `setdefault` sehingga override eksplisit tetap jalan.
- [EVIDENCE: FULL] `task010_check.py` -> EXIT=0 -> `SUMMARY: 11/11 passed`. Isi dibaca: 11 cek nyata; cek baru `storage url` (url + location absolut) dan `upload roundtrip` (anon 403, SVG 400, staff POST 200, GET url 200, file on-disk, bersihkan probe).
- [EVIDENCE: FULL] Reproduksi independen: `storage.url('probe.png')` = `/media/uploads/probe.png`; `a/b.png` = `/media/uploads/a/b.png`; `MEDIA_URL` absolut `https://cdn.example.com/media/` = `https://cdn.example.com/media/uploads/x.png`; `MEDIA_URL='/static/media'` = `/static/media/uploads/x.png`; `CKEditor5Storage(location=..., base_url='/custom/u/')` menghormati override.
- [EVIDENCE: FULL] Roundtrip HTTP: anon 403; staff PNG 200 `{"url": "/media/uploads/rvprobe.png"}`; GET url 200 `image/png`; on-disk True; SVG 400; `media/uploads` bersih setelah tes (0 file).
- [EVIDENCE: FULL] `manage.py check` -> EXIT=0 -> `System check identified no issues (0 silenced).`; `makemigrations --check --dry-run` -> EXIT=0 -> `No changes detected`.
- [EVIDENCE: FULL] `git diff 717771f -- web_smknj/storage.py` kosong (working tree == commit); settings/urls/models/requirements/migrations/templates tidak berubah di commit fix.

Verdict: [REVIEW: spec PASS] [REVIEW: quality PASS] [APPROVED-TASK]. Finding High `base_url` tertutup. Low tersisa sebagai deferral non-blocking: README.md:72 stale, `width` bukan kunci CKEditor 5, skrip gate temp tidak di-commit.

Status: `[NEXT: @verifier]`.

---

# Verifikasi TASK-010

Verifier: @verifier. HEAD `717771f`. Bukti baru, termasuk skrip verifier independen.

- [EVIDENCE: FULL] `git show --stat 8f9a148 ab33887 717771f` -> exit 0 -> 7 path scope (requirements, settings, urls, storage, models, migrasi 0011, task file). `git diff --name-only 8f9a148^ 717771f -- "*.html"` -> kosong.
- [EVIDENCE: FULL] `manage.py check` -> exit 0 -> `System check identified no issues (0 silenced).` tanpa `ckeditor.W001`.
- [EVIDENCE: FULL] `makemigrations --check --dry-run` -> exit 0 -> `No changes detected`. `migrate --plan` (sqlite override) -> exit 0 -> memuat `0011_...` + 3 `Alter field`.
- [EVIDENCE: FULL] `task010_check.py` -> exit 0 -> `SUMMARY: 11/11 passed`; isi dibaca, assert nyata.
- [EVIDENCE: FULL] `verifier_task010.py` (baru, independen) -> exit 0 -> `6/6 passed`: storage.url `/media/uploads/x`; admin `CKEditor5Widget` both; verbose_name `content`/`deskripsi lengkap`/`deskripsi`; upload roundtrip `GET=200` + on-disk + anon 403 + SVG 400 + `leftovers=0`; 0011 `AlterField=3` dep 0010; 0001-0010 utuh.
- [EVIDENCE: FULL] Grep runtime `ckeditor.fields|ckeditor_uploader|RichTextField` -> 0 match (sisa hanya komentar requirements, `0001_initial.py` historis, dokumen team-board).

Verdict: [VERIFIED]. Finding High `base_url` tertutup. Tidak ada temuan baru.

Status: `[NEXT: @auditor]`.

---

# Review TASK-012

Reviewer: @reviewer
Commit: 4c53680
Perintah: `git show --stat 4c53680`; `task012_check.py` (exit 0, `RESULT: PASS`); probe subprocess independen; `findstr` deploy.bat; `manage.py check`; `check --deploy` tanpa/dengan `DJANGO_BEHIND_TLS_PROXY=1`.

- [REVIEW: spec PASS] Scope tepat 4 path: `deploy.bat`, `web_smknj/production_settings.py`, `README.md`, task file. Hunk README hanya tabel env deploy + langkah deploy + bagian proxy TLS/staging, bukan perubahan task lain. `deploy.bat` tanpa `DJANGO_HTTPS=0` dan tanpa override `DJANGO_ALLOWED_HOSTS`/`DJANGO_CSRF_TRUSTED_ORIGINS` (findstr exit 1, 0 match); load `deploy.env` baris 7 tetap; DB setting tetap. `production_settings.py` menambah `SECURE_PROXY_SSL_HEADER` hanya saat `DJANGO_BEHIND_TLS_PROXY == "1"`, default absent.
- [REVIEW: quality PASS] Probe independen: tanpa flag -> header None, HTTPS on; `=1` -> `['HTTP_X_FORWARDED_PROTO','https']`; `=true`/garbage -> header None; `DJANGO_HTTPS=0` -> redirect/HSTS/cookie off; `DJANGO_HTTPS=0`+`=1` -> header set, security off.
- [EVIDENCE] RED/GREEN di task cocok: RED exit 1 (5 FAIL), GREEN exit 0 (14 PASS). `task012_check.py` isi dibaca, assert nyata (bukan echo).
- [EVIDENCE] `manage.py check` -> exit 0, `System check identified no issues (0 silenced).` `check --deploy` tanpa flag vs `=1` -> warning identik (hanya `security.W009` dari SECRET_KEY uji pendek), tidak ada warning baru.
- [EVIDENCE] README konsisten: Waitress listen HTTP `0.0.0.0:8000`, TLS wajib di reverse proxy yang menimpa `X-Forwarded-Proto`; tidak menjanjikan HTTPS untuk port 8000 tanpa proxy.
- [APPROVED-TASK]

Catatan risiko: `SECURE_PROXY_SSL_HEADER` hanya aman bila proxy menimpa header klien; jangan aktifkan bila Waitress terekspos langsung. HSTS preload tetap keputusan operasional domain.

Status: `[NEXT: @verifier]`.

---

# Review TASK-015

Reviewer: @reviewer
Commit: 60c558a
Perintah: `git show --stat 60c558a`; `git diff 60c558a^ 60c558a -- otak_aplikasi/views.py`; `task015_check.py` (exit 0); `review015_independent.py` (reviewer, exit 0, 12/12 PASS); `manage.py check`.

- [REVIEW: spec PASS] Scope tepat 2 path: `otak_aplikasi/views.py` (1 baris) + task file. Diff hanya `...all()` -> `...all().order_by('nama_lab', 'id')` di `fasilitas()` L72. Template, cache key, perilaku lain tidak berubah. `views.py` bersih vs HEAD.
- [REVIEW: quality PASS] `FasilitasLab` tanpa `Meta.ordering`, `nama_lab` tidak unik -> `id` tie-break benar; prefetch/select_related tetap, tanpa N+1 baru.
- [EVIDENCE] RED/GREEN cocok dengan perintah task; keduanya dijalankan ulang. `task015_check.py` exit 0: `paginator_warnings=0`, `view_warnings=0`, `status=200`, dua render alfabetis identik, `RESULT=PASS`. Script dibaca: assert nyata, settings sementara + sqlite `:memory:` -> DB dev `mysql/smknj` tidak tersentuh.
- [EVIDENCE] Tes independen reviewer exit 0: warning 0 di page 1 & 2; dua render identik dan alfabetis; 8 objek tepat sekali lintas halaman; urutan id stabil saat `nama_lab` duplikat.
- [EVIDENCE] `manage.py check` -> exit 0, `System check identified no issues (0 silenced).`
- [FINDING: Low] `TASK-015.md`: evidence pakai heading `### RED/GREEN`, bukan tag schema `[EVIDENCE: ...]` (protocol L11). Isi benar; perbaiki saat edit berikutnya.
- [APPROVED-TASK]

Catatan risiko: cache 1 jam menyimpan `page_obj`; urutan stabil membuat cache konsisten. Cache key dari `page` mentah tetap isu Low terpisah. Entri cache lama valid sampai TTL habis.

Status: `[NEXT: @verifier]`.

---

# Verifikasi Independen TASK-012

Verifier: @verifier
Commit: 4c53680
Perintah: `git show --stat 4c53680`; `git diff 4c53680 HEAD -- deploy.bat web_smknj/production_settings.py`; `findstr` deploy.bat; `task012_check.py`; `verifier_task012_independent.py`; `manage.py check`; `check --deploy` tanpa/dengan flag.

- [EVIDENCE: FULL] `git show --stat 4c53680` -> exit 0 -> tepat 4 path (task, README, deploy.bat, production_settings.py); `settings.py` tidak tersentuh. Diff `4c53680..HEAD` untuk deploy.bat/production_settings.py kosong.
- [EVIDENCE: FULL] `findstr /i "DJANGO_HTTPS=0" deploy.bat` -> exit 1; `findstr /i "DJANGO_ALLOWED_HOSTS" deploy.bat` -> exit 1 (0 match keduanya).
- [EVIDENCE: FULL] `task012_check.py` -> exit 0 -> 14 PASS, `RESULT: PASS`; isi dibaca, assert nyata.
- [EVIDENCE: FULL] Skrip independen verifier -> exit 0 -> 14/14 PASS: default proxy `None` + redirect `True`; `=1` tuple benar; `=true`/garbage `None`; `DJANGO_HTTPS=0` redirect/cookie/HSTS off; `0`+flag header set tapi HTTPS tetap off.
- [EVIDENCE: FULL] `manage.py check` -> exit 0, no issues. `check --deploy` tanpa vs dengan `DJANGO_BEHIND_TLS_PROXY=1` -> exit 0 keduanya, `Compare-Object` kosong (hanya `security.W009` dummy). Tidak ada warning baru.
- [EVIDENCE: FULL] README konsisten: default HTTPS `1`, opt-in `DJANGO_BEHIND_TLS_PROXY=1`, proxy wajib menimpa `X-Forwarded-Proto`, `DJANGO_HTTPS=0` hanya staging lokal.
- deploy.bat tidak dieksekusi.

[TASK-012 verified]

Status: `[NEXT: @auditor]`.

---

# Review TASK-013

Reviewer: @reviewer
Commit: 1354439
Perintah: `git show --stat 1354439`; `task013_check.py` (exit 0, 8/8); probe independen reviewer (16/16 PASS); probe bypass/edge; batas 5 MiB; `manage.py check`; `check --deploy`.

- [REVIEW: spec PASS] Scope tepat 2 path: `web_smknj/settings.py` + task file, tanpa file sesi lain. `CKEDITOR_5_MAX_FILE_SIZE = 5`, tipe upload persis `['jpg','jpeg','png','gif','webp']`, `SECURE_CONTENT_TYPE_NOSNIFF = True`; permission `staff` dan `ALLOW_ALL_FILE_TYPES=False` utuh.
- [REVIEW: quality PASS] Satuan MB sesuai validator (`max_size * 1024 * 1024`); `SecurityMiddleware` aktif sehingga nosniff berlaku; tidak ada konflik dengan `production_settings.py`.
- [EVIDENCE] RED/GREEN cocok dengan perintah task; GREEN dijalankan ulang exit 0 8/8. Script dibaca: assert nyata, sqlite `:memory:` + `MEDIA_ROOT` temp -> DB/media dev tidak disentuh.
- [EVIDENCE] Probe independen 16/16: 1 MB -> 200, 6 MB gambar asli (6.052.677 byte) -> 400 `"File should be at most 5 MB."`, SVG -> 400, anon -> 403, non-staff -> 403. Batas 5.242.880 -> 200, 5.242.881 -> 400, 10 MB -> 400. Bypass SVG/HTML bernama `.png` -> 400; PNG bernama `.html`/`.php` -> 400. `media/uploads` repo bersih sesudah tes.
- [EVIDENCE] `manage.py check` -> exit 0. `check --deploy` -> 6 warning (W004, W008, W009, W012, W016, W018), tanpa W020, tidak ada warning baru.
- [FINDING: Low] `env/Lib/site-packages/django_ckeditor_5/storage_utils.py` — PNG rusak memicu `SyntaxError` PIL yang tidak ditangkap -> 500. Perilaku pustaka, sudah ada sebelum commit, di luar scope.
- [FINDING: Low] `.team-board/tasks/TASK-013.md` — evidence pakai heading `### RED/GREEN`, bukan tag schema `[EVIDENCE: ...]`. Isi benar.
- [APPROVED-TASK]

Catatan risiko: bmp/tiff kini ditolak (sesuai brief). Orphan `media/uploads/` tetap perlu pembersihan berkala, di luar scope.

Status: `[NEXT: @verifier]`.

---

# Verifikasi Independen TASK-015

Verifier: @verifier
Commit: 60c558a
Perintah: `git show --stat 60c558a`; `git show 60c558a -- otak_aplikasi/views.py`; `git status --porcelain otak_aplikasi/views.py`; `git diff 60c558a -- otak_aplikasi/views.py`; `manage.py check`; `task015_check.py`; `verifier015_independent.py` (baru, 8 lab + nama duplikat, halaman 1 dan 2).

- [EVIDENCE: FULL] `git show --stat 60c558a` -> exit 0 -> 2 path: `.team-board/tasks/TASK-015.md` (+62), `otak_aplikasi/views.py` (+1/-1). `git show 60c558a -- otak_aplikasi/views.py` -> tepat 1 baris diff: `...prefetch_related('peralatan').all()` -> `...all().order_by('nama_lab', 'id')` di `fasilitas()` L72. `git status --porcelain otak_aplikasi/views.py` -> kosong; `git diff 60c558a -- otak_aplikasi/views.py` -> kosong (tidak ada perubahan lain).
- [EVIDENCE: FULL] `manage.py check` -> exit 0 -> `System check identified no issues (0 silenced).`
- [EVIDENCE: FULL] `task015_check.py` -> exit 0 -> `paginator_warnings=0`, `view_status=200`, `view_warnings=0`, `orders_equal=True`, `order_sorted_by_nama_lab=True`, `RESULT=PASS`. Isi dibaca (105 baris): assert nyata via `ok = len(paginator_hits)==0 and ... and orders[0]==sorted(orders[0])`; settings sementara di temp dir menimpa `DATABASES` ke sqlite `:memory:` + LocMemCache -> DB dev tidak tersentuh.
- [EVIDENCE: FULL] `verifier015_independent.py` (baru, tidak pakai script coder/reviewer) -> exit 0 -> 17/17 PASS: halaman 1 = 6 objek, halaman 2 = 2 objek; 0 `UnorderedObjectListWarning` di page 1, page 2, dan konstruksi Paginator; 8 objek muncul tepat sekali (tanpa ganda/hilang); gabungan urut `(nama_lab, id)`; 3 render berulang identik; dua `Lab A` urut id asc (7,8); queryset langsung urut dan id unik. Nama diinsert terbalik alfabetis (Lab G..Lab A) supaya urutan native sqlite tidak menyamarkan hasil.
- Tidak ada perubahan cache key, template, atau perilaku lain. DB dev (`mysql/smknj`) tidak disentuh.

[TASK-015 verified]

Status: `[NEXT: @auditor]`.


# Review & Verifikasi TASK-016 (@conductor inline)

- Reviewer/verifier subagent kena batas pemakaian; gate dijalankan inline atas working tree yang sama.
- [REVIEW: spec PASS] 9 poin interface terpasang (skip link kontak + 3 detail standalone, border form kontras, role banner, nested main, label search, marquee fokus, navbar aria-expanded/controls dengan target id valid, tab ARIA + JS).
- [REVIEW: quality PASS] `manage.py check` exit 0; `task016_check.py` 28/28 PASS; `task016_indep.py` 0 multi-main, 0 border-line kontrol form, 5 border-muted, label sidebar ada; `node --check` inline navbar + jurusan exit 0; tidak ada `|safe`.
- [VERIFY: PASS] `border-muted` 7.45:1 vs `bg-surface` (≥3:1). Deviasi `border-ink/30` (1.94:1) dibenarkan brief.
- [UNCOMMITTED BY DECISION] Tidak ada commit; file UI sesi lain tidak di-revert.

[TASK-016 verified]
[NEXT: @auditor]


# Review & Verifikasi TASK-017 (@conductor inline)
- [REVIEW: spec PASS] Token UUID menggantikan id numerik pada URL + view + 2 template; migrasi 0012 aman untuk baris lama (add null -> isi UUID -> alter unique).
- [REVIEW: quality PASS] task017_check.py 11 PASS: token unik, valid 200, id numerik 404, token acak 404, detail memuat token. check exit 0; makemigrations No changes detected.
[TASK-017 verified]

# Review & Verifikasi TASK-018 (@conductor inline)
- [REVIEW: spec PASS] Middleware POST-only; limit /admin/login/ 5/300s dan /kontak/ 5/600s; GET dan path lain tidak terkena.
- [REVIEW: quality PASS] task017_check.py: kontak/admin 5 lolos lalu 429; cache key SHA-256; Retry-After.
[TASK-018 verified]

# Review & Verifikasi TASK-011 round 2 (@conductor inline)
- [REVIEW: spec PASS] Item 1-7; fix regresi max-h-[320px], Monitoring row-span kondisional, kartu sisa 2-berita full width.
- [REVIEW: quality PASS] task011_check.py 18 PASS; 4 route 200 tanpa tag literal; check exit 0.
[TASK-011 verified]
[e5334f4 committed; TASK-016 hunks tetap unstaged]


# Review & Verifikasi TASK-019 (@conductor inline)
- [REVIEW: spec PASS] 8 test awal: token unduhan, upload limit/tipe/permission, rate limit, kontak invalid, pagination, media traversal.
- [REVIEW: quality PASS] `manage.py test otak_aplikasi` OK di MySQL test DB; `serve_media` resolve MEDIA_ROOT per request (fix override test).
[TASK-019 verified 1137830]

# Review & Verifikasi TASK-020 (@conductor inline)
- [REVIEW: spec PASS] Filter `rich_text` nh3 allowlist dipakai 4 field konten; excerpt tetap striptags.
- [REVIEW: quality PASS] `<script>`, `onclick`, `onerror`, `javascript:` hilang; `<b>`, `<strong>`, link https + rel bertahan; 10 test OK.
[TASK-020 verified 4f0db76]

# Review & Verifikasi TASK-021 (@conductor inline)
- [REVIEW: spec PASS] 13 Medium di commit; 2 Medium (kontak, navbar) menunggu TASK-016 karena hunk bercampur UI.
- [REVIEW: quality PASS] task021_check.py 29 PASS; heading, progressbar, aria-current, live region, alt, dt/dd.
[TASK-021 verified 5e32105]

# Review & Verifikasi TASK-022 (@conductor inline)
- [REVIEW: spec PASS] Bomb guard 400, cache key hash, Content-Disposition sanitasi, sesi 12 jam, secret wajib.
- [REVIEW: quality PASS] 11 test OK; bomb 900 MP -> 400 JSON; check exit 0.
[TASK-022 verified 29ad260]
