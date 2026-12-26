# Tim Redaksi dan Anggota pada Berita Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Berita menampilkan tim redaksi dan anggota yang mengerjakannya secara dinamis dari database, termasuk logo tim dan modal detail anggota.

**Architecture:** Dua model baru (`TimRedaksi`, `AnggotaTimRedaksi`) berelasi ke `news` lewat FK opsional dan M2M. Admin mengelola tim beserta inline anggota dan memvalidasi konsistensi tim/anggota pada form Berita. View detail berita memuat tim dan anggota aktif, template menampilkan header dinamis, bagian **"Dikerjakan oleh"**, dan `<dialog>` modal.

**Tech Stack:** Django 4.2, Django Admin, Django templates, Tailwind CSS (CDN), vanilla JavaScript.

**Spec:** `docs/superpowers/specs/2026-12-26-tim-redaksi-berita-design.md`

## Global Constraints

- Label bagian anggota di detail berita wajib **"Dikerjakan oleh"**.
- Berita lama tanpa tim tetap memakai fallback statis "Redaksi SMK Nurul Jadid" / "Berita Sekolah".
- Hanya anggota `aktif=True` yang tampil di halaman publik.
- Logo tim mendukung transparansi (preserve alpha, output `.webp`); foto anggota mengikuti kompresi standar.
- Anggota yang dipilih pada berita harus berasal dari tim redaksi berita tersebut; validasi di form admin.
- Tidak menambah halaman publik khusus daftar tim dan tidak menampilkan tim di kartu daftar berita/beranda.
- Jangan menulis API key atau isi `local_settings.py` ke dokumentasi/commit.

## Review Focus

- Berita lama tanpa `tim_redaksi` harus tetap tampil utuh dan tidak menampilkan bagian "Dikerjakan oleh".
- Perubahan tim/anggota pada berita yang sudah ada tidak boleh salah menolak kombinasi valid karena data M2M lama.
- Anggota nonaktif tidak boleh muncul di halaman publik maupun modal.
- Data teks anggota berisi tanda kutip/baris baru tetap aman dirender di atribut HTML dan modal.
- Berita dengan tim tetapi tanpa anggota aktif tetap menampilkan identitas tim tanpa bagian "Dikerjakan oleh" kosong.

---

### Task 1: Model Tim Redaksi, Anggota, dan Relasi Berita

**Files:**
- Modify: `otak_aplikasi/models.py`
- Create: `otak_aplikasi/migrations/0033_timredaksi_anggotatimredaksi_news_redaksi.py` (generated)
- Test: `otak_aplikasi/tests.py`

**Interfaces:**
- Produces `TimRedaksi` fields: `nama`, `logo`, `deskripsi`, `created_at`, `updated_at`; `preserve_alpha("logo") == True`.
- Produces `AnggotaTimRedaksi` fields: `tim`, `nama`, `job`, `foto`, `deskripsi`, `urutan`, `aktif`, `created_at`, `updated_at`; related name `tim.anggota`.
- Produces `news.tim_redaksi` (FK `SET_NULL`, nullable) and `news.anggota_tim` (M2M `AnggotaTimRedaksi`, blank).
- Upload paths: `tim_redaksi/logos/` and `tim_redaksi/anggota/` with randomized filenames.

- [ ] **Step 1: Write failing model tests**

Add `TimRedaksiModelTests` in `otak_aplikasi/tests.py` asserting:
- `TimRedaksi.objects.create(nama="Redaksi Uji")` and member ordering by `urutan`, `id`.
- `anggota.tim == tim` and `list(tim.anggota.all())` works.
- `news` can attach `tim_redaksi` and `anggota_tim`.
- Uploading `rgba_png_bytes()` as `TimRedaksi.logo` stores a randomized `.webp` under `tim_redaksi/logos/` with alpha 0 preserved.
- `AnggotaTimRedaksi` photo upload is renamed under `tim_redaksi/anggota/`.

- [ ] **Step 2: Run tests to verify failure**

Run: `env/bin/python manage.py test otak_aplikasi.tests.TimRedaksiModelTests`
Expected: FAIL `ImportError`/name not defined for `TimRedaksi`.

- [ ] **Step 3: Implement models and migration**

Add path helpers and `preserve_alpha` for `TimRedaksi.logo`; add models and relation fields to `news`. Run:
`env/bin/python manage.py makemigrations otak_aplikasi --name timredaksi_anggotatimredaksi_news_redaksi`
then `env/bin/python manage.py migrate`.

- [ ] **Step 4: Run model tests and system checks**

Run: `env/bin/python manage.py test otak_aplikasi.tests.TimRedaksiModelTests`
Expected: all pass.
Run: `env/bin/python manage.py check && env/bin/python manage.py makemigrations --check --dry-run`
Expected: no issues, no pending migrations.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/models.py otak_aplikasi/migrations/0033_timredaksi_anggotatimredaksi_news_redaksi.py otak_aplikasi/tests.py
git commit -m "feat: add editorial team models"
```

---

### Task 2: Admin Tim Redaksi dan Validasi Redaksi Berita

**Files:**
- Modify: `otak_aplikasi/admin.py`
- Test: `otak_aplikasi/test_admin.py`

**Interfaces:**
- Consumes models from Task 1.
- Produces `AnggotaTimRedaksiInline` attached to `TimRedaksiAdmin`.
- Produces `NewsAdminForm` whose `clean()` adds error to `anggota_tim` when selected members are not from `tim_redaksi`.
- Registers `TimRedaksiAdmin` and `AnggotaTimRedaksiAdmin`; extends `NewsAdmin` with `tim_redaksi`, `anggota_tim`, and `form = NewsAdminForm`.

- [ ] **Step 1: Write failing admin tests**

Extend `AdminTestDataMixin.create_minimal_data()` with one `TimRedaksi`, one `AnggotaTimRedaksi`, and another member/team as needed. Add tests:
- GET tim change page renders inline member fields and logo preview widget.
- Superuser GET `admin:otak_aplikasi_timredaksi_changelist`, add/change, and `anggotatimredaksi` changelist/add/change return 200.
- POST `admin:otak_aplikasi_news_add` with a member from another team returns 200 with error and does not create berita.
- POST with matching team/member returns 302 and persists both relations.

- [ ] **Step 2: Run tests to verify failure**

Run: `env/bin/python manage.py test otak_aplikasi.test_admin.AdminSmokeTests otak_aplikasi.test_admin.AdminConfigurationTests`
Expected: FAIL because models/admin/form are missing.

- [ ] **Step 3: Implement admin classes, form validation, and NewsAdmin fieldsets**

Add admin registrations and form; keep `autocomplete_fields` valid with `search_fields`. Add `NewsAdminForm` validation using `cleaned_data` so existing M2M values do not interfere.

- [ ] **Step 4: Run admin tests**

Run: `env/bin/python manage.py test otak_aplikasi.test_admin`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/admin.py otak_aplikasi/test_admin.py
git commit -m "feat: manage editorial team in admin"
```

---

### Task 3: Detail Berita Dinamis, Bagian "Dikerjakan oleh", dan Modal

**Files:**
- Modify: `otak_aplikasi/views.py`
- Modify: `otak_aplikasi/templates/berita/detail_berita.html`
- Test: `otak_aplikasi/tests.py`

**Interfaces:**
- Consumes `news.tim_redaksi` and `news.anggota_tim` from Task 1.
- View prefetches active members in order into `berita.anggota_aktif`.
- Template renders team logo/name if available, fallback static otherwise; renders active members under "Dikerjakan oleh" with `data-redaksi-trigger` attributes and a `<dialog id="redaksi-modal">`.

- [ ] **Step 1: Write failing view/render tests**

Add `BeritaRedaksiDetailTests(BaseTest)` in `otak_aplikasi/tests.py`:
- Berita with team logo, active members (ordered), and inactive member: response 200 contains logo URL alt `Logo <nama tim>`, team name, "Dikerjakan oleh", active names/jobs, modal id, member modal data (`data-nama`, `data-job`, `data-foto`, `data-tim`, `data-deskripsi`), and does not contain inactive member or static "Redaksi SMK Nurul Jadid".
- Berita without team: response contains static fallback and does not contain `id="redaksi-modal"` or "Dikerjakan oleh".
- Berita with team but no active members: team shown, "Dikerjakan oleh" absent.
- Member description containing quotes/newlines is HTML-escaped in the response.

- [ ] **Step 2: Run tests to verify failure**

Run: `env/bin/python manage.py test otak_aplikasi.tests.BeritaRedaksiDetailTests`
Expected: FAIL because view/template do not yet render team data.

- [ ] **Step 3: Implement view prefetch and template/modal**

Update `detail_berita` to select team/category and prefetch active members into `anggota_aktif`. Update header fallback logic, add "Dikerjakan oleh" section, and add dialog plus vanilla JS using `showModal()`/`close()`.

- [ ] **Step 4: Run render tests and JS syntax check**

Run: `env/bin/python manage.py test otak_aplikasi.tests.BeritaRedaksiDetailTests`
Expected: all pass.
Run `node --check` on any extracted JS, or verify inline script extraction if kept inline.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/views.py otak_aplikasi/templates/berita/detail_berita.html otak_aplikasi/tests.py
git commit -m "feat: show editorial team on news detail"
```

---

### Task 4: Dokumentasi dan Verifikasi Penuh

**Files:**
- Modify: `README.md`
- Modify: `docs/pages.md`

- [ ] **Step 1: Update docs**

Document tim redaksi/anggota fields, admin management, dynamic news header, "Dikerjakan oleh", modal behavior, and fallback for old news. Update test count badge if shown.

- [ ] **Step 2: Run full verification**

Run:
```bash
env/bin/python manage.py test otak_aplikasi
env/bin/python manage.py check
env/bin/python manage.py makemigrations --check --dry-run
git diff --check
```
Expected: all tests pass, no check errors, no pending migrations, clean diff whitespace.

- [ ] **Step 3: Check UI on local server**

Verify desktop and mobile detail berita with team data: logo, member cards, modal opens/closes via button, Escape, and backdrop. Confirm old news fallback still renders.

- [ ] **Step 4: Commit docs**

```bash
git add README.md docs/pages.md
git commit -m "docs: document editorial team feature"
```
