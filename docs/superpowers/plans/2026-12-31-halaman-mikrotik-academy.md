# Halaman MikroTik Academy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tambah halaman `/mikrotik-academy/` beserta model admin Trainer MikroTik, navigasi, dan pengujiannya.

**Architecture:** Satu model baru `TrainerMikroTik` dengan admin dan migrasi. Satu view statis yang mengirim daftar trainer aktif ke template. Redirect lama `/mikrotik-academy` dihapus dari middleware. Navbar desktop dan mobile mendapat tautan baru.

**Tech Stack:** Django 4.2, MySQL, Django Admin, Django Templates, Tailwind CDN, Django test framework.

**Spec:** `docs/superpowers/specs/2026-12-31-halaman-mikrotik-academy-design.md`

## Global Constraints

- Halaman hanya memakai fakta program di spec. Jangan tulis klaim "MikroTik Latvia", angka kelulusan, biaya, jadwal, kutipan kepala sekolah, atau nama trainer palsu.
- Teks halaman statis di template. Hanya data trainer yang memakai model admin.
- Jangan tambah seed dummy trainer.
- Database development adalah MySQL `smknj` di `127.0.0.1:3306` user `root` tanpa password. Jangan jalankan perintah Django dengan `DJANGO_SETTINGS_MODULE=web_smknj.production_settings`.
- Backup database development ke `/tmp/opencode/backup_smknj_<timestamp>.sql` sebelum `migrate`.
- Jalankan perintah Python dengan `env/bin/python`.
- Jangan commit `.serena/`, `.superpowers/`, `AGENTS.md`, atau `docs/agents/`.
- Commit setiap task setelah test yang disentuh lulus.
- Jangan push atau merge tanpa izin pengguna.

## Review Focus

- Daftar trainer kosong atau semua nonaktif: halaman tetap 200 dan menampilkan "Belum ada data trainer." (Task 2).
- Trainer tanpa foto: kartu trainer tidak merender tag `<img>` dan tetap menampilkan ikon pengganti (Task 2).
- URL `/mikrotik-academy` tanpa garis miring: tidak redirect ke `/program-studi/`, tetapi 301 ke `/mikrotik-academy/` (Task 2).
- Upload foto trainer dengan nama asli: file disimpan di folder `trainer_mikrotik/` dengan nama acak dan ekstensi huruf kecil (Task 1).
- Model admin baru: `TrainerMikroTik` tampil di grup "Program & Akademik", tidak ada grup "Lainnya" (test admin yang sudah ada, dijalankan di Task 1).

---

### Task 1: Model, Migrasi, dan Admin Trainer MikroTik

**Files:**
- Modify: `otak_aplikasi/models.py`
- Create: `otak_aplikasi/migrations/0043_trainermikrotik.py` (hasil `makemigrations`)
- Modify: `otak_aplikasi/admin.py`
- Modify: `otak_aplikasi/templatetags/admin_navigation.py`
- Modify: `otak_aplikasi/test_admin.py`
- Create: `otak_aplikasi/test_mikrotik_academy.py`

**Interfaces:**
- `trainer_upload_path(instance, filename) -> str` di `otak_aplikasi/models.py`, memakai `_random_upload_name('trainer_mikrotik/', filename)`.
- `TrainerMikroTik(ImageCompressedModel)`: `nama` CharField(200), `sertifikasi` CharField(200), `deskripsi` TextField(blank=True, default=''), `image` ImageField(upload_to=`trainer_upload_path`, blank=True, null=True), `urutan` PositiveIntegerField(default=0), `aktif` BooleanField(default=True), `created_at` DateTimeField(auto_now_add=True), `updated_at` DateTimeField(auto_now=True). `Meta.ordering = ('urutan', 'id')`, `verbose_name = 'Trainer MikroTik'`. `__str__` mengembalikan `nama`.
- `TrainerMikroTikAdmin(AdminImagePreviewMixin, admin.ModelAdmin)`: `thumbnail_field = 'image'`, `list_display = ('thumbnail_preview', 'nama', 'sertifikasi', 'urutan', 'aktif')`, `list_filter = ('aktif',)`, `search_fields = ('nama', 'sertifikasi')`, `ordering = ('urutan', 'id')`.
- `ADMIN_GROUPS` di `otak_aplikasi/templatetags/admin_navigation.py`: grup "Program & Akademik" memuat `TrainerMikroTik`.
- `AdminTestDataMixin.create_minimal_data` membuat `TrainerMikroTik` agar smoke test admin punya data.

- [ ] **Step 1: Tulis test yang gagal**

Buat `otak_aplikasi/test_mikrotik_academy.py`:

```python
from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase

from .models import TrainerMikroTik, trainer_upload_path


class TrainerMikroTikModelTests(TestCase):
    def test_defaults_ordering_and_str(self):
        kedua = TrainerMikroTik.objects.create(
            nama="Trainer B", sertifikasi="MTCNA", urutan=2
        )
        pertama = TrainerMikroTik.objects.create(
            nama="Trainer A", sertifikasi="MTCRE", urutan=1
        )
        nol = TrainerMikroTik.objects.create(nama="Trainer C", sertifikasi="MTCNA")

        self.assertEqual(pertama.sertifikasi, "MTCRE")
        self.assertEqual(pertama.deskripsi, "")
        self.assertTrue(pertama.aktif)
        self.assertIsNotNone(pertama.created_at)
        self.assertIsNotNone(pertama.updated_at)
        self.assertEqual(str(pertama), "Trainer A")
        self.assertEqual(list(TrainerMikroTik.objects.all()), [nol, pertama, kedua])

    def test_ordering_uses_id_when_urutan_same(self):
        a = TrainerMikroTik.objects.create(nama="A", sertifikasi="MTCNA")
        b = TrainerMikroTik.objects.create(nama="B", sertifikasi="MTCNA")

        self.assertEqual(list(TrainerMikroTik.objects.all()), [a, b])

    def test_upload_path_uses_random_name_in_trainer_folder(self):
        path = trainer_upload_path(None, "Foto Trainer.JPG")

        self.assertTrue(path.startswith("trainer_mikrotik/"))
        self.assertTrue(path.endswith(".jpg"))
        self.assertNotIn("Foto Trainer", path)


class TrainerMikroTikAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            "admin-trainer", "trainer@example.com", "pass"
        )

    def test_registered_with_expected_configuration(self):
        self.assertIn(TrainerMikroTik, admin.site._registry)
        model_admin = admin.site._registry[TrainerMikroTik]
        self.assertEqual(model_admin.thumbnail_field, "image")
        self.assertEqual(
            tuple(model_admin.list_display),
            ("thumbnail_preview", "nama", "sertifikasi", "urutan", "aktif"),
        )
        self.assertEqual(tuple(model_admin.list_filter), ("aktif",))
        self.assertEqual(tuple(model_admin.search_fields), ("nama", "sertifikasi"))
        self.assertEqual(tuple(model_admin.ordering), ("urutan", "id"))

    def test_changelist_renders(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:otak_aplikasi_trainermikrotik_changelist"))
        self.assertEqual(response.status_code, 200)
```

Tambahkan import `reverse` pada baris import Django di file itu.

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_mikrotik_academy`

Expected: FAIL karena `TrainerMikroTik` dan `trainer_upload_path` belum ada.

- [ ] **Step 3: Implementasi model dan migrasi**

Di `otak_aplikasi/models.py`:

1. Tambah helper setelah `lab_upload_path`:
   `def trainer_upload_path(instance, filename): return _random_upload_name('trainer_mikrotik/', filename)`
2. Tambah kelas `TrainerMikroTik(ImageCompressedModel)` di akhir file sesuai Interfaces.

Jalankan: `env/bin/python manage.py makemigrations otak_aplikasi`

Expected: file `otak_aplikasi/migrations/0043_trainermikrotik.py` dibuat.

- [ ] **Step 4: Implementasi admin, grup menu, dan fixture test admin**

Di `otak_aplikasi/admin.py`, tambah `@admin.register(TrainerMikroTik)` dan kelas `TrainerMikroTikAdmin` sesuai Interfaces. Pastikan `TrainerMikroTik` diimpor dari `.models`.

Di `otak_aplikasi/templatetags/admin_navigation.py`, tambah `"TrainerMikroTik"` di akhir tuple grup "Program & Akademik".

Di `otak_aplikasi/test_admin.py`:

1. Impor `TrainerMikroTik`.
2. Di `AdminTestDataMixin.create_minimal_data`, tambah:
   `cls.trainer = TrainerMikroTik.objects.create(nama="Trainer Uji", sertifikasi="MTCNA")`

- [ ] **Step 5: Jalankan test dan pastikan lulus**

Run: `env/bin/python manage.py test otak_aplikasi.test_mikrotik_academy otak_aplikasi.test_admin`

Expected: PASS, termasuk test menu admin yang sudah ada (tidak ada grup "Lainnya").

- [ ] **Step 6: Commit**

```bash
git add otak_aplikasi/models.py otak_aplikasi/migrations/0043_trainermikrotik.py otak_aplikasi/admin.py otak_aplikasi/templatetags/admin_navigation.py otak_aplikasi/test_admin.py otak_aplikasi/test_mikrotik_academy.py
git commit -m "feat: tambah model dan admin Trainer MikroTik"
```

---

### Task 2: Halaman `/mikrotik-academy/`

**Files:**
- Modify: `otak_aplikasi/views.py`
- Modify: `otak_aplikasi/urls.py`
- Modify: `otak_aplikasi/middleware.py`
- Modify: `otak_aplikasi/test_legacy_redirects.py`
- Modify: `otak_aplikasi/test_mikrotik_academy.py`
- Create: `otak_aplikasi/templates/program/mikrotik_academy.html`

**Interfaces:**
- `mikrotik_academy(request)` di `otak_aplikasi/views.py`: `trainers = TrainerMikroTik.objects.filter(aktif=True).order_by('urutan', 'id')`, lalu `render(request, 'program/mikrotik_academy.html', {'trainers': trainers})`.
- URL: `path('mikrotik-academy/', views.mikrotik_academy, name='mikrotik_academy')`.
- Template memakai context `trainers`; setiap trainer menampilkan `trainer.image` (jika ada) dengan `alt="Foto {{ trainer.nama }}"`, `trainer.nama`, `trainer.sertifikasi`, dan `trainer.deskripsi` bila tidak kosong.
- Template wajib memuat string: `MikroTik Academy`, `MTCNA`, `Roadmap Belajar`, `Materi MTCNA`, `Tanya Jawab`, `Belum ada data trainer.`, serta elemen `id="roadmap"`, `href="#roadmap"`, dan tautan `{% url 'kontak' %}`.

- [ ] **Step 1: Tulis test yang gagal**

Tambahkan di `otak_aplikasi/test_mikrotik_academy.py`:

```python
class MikroTikAcademyPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.aktif = TrainerMikroTik.objects.create(
            nama="Trainer Aktif", sertifikasi="MTCNA", deskripsi="Instruktur jaringan", urutan=1
        )
        cls.aktif_kedua = TrainerMikroTik.objects.create(
            nama="Trainer Kedua", sertifikasi="MTCRE", urutan=2
        )
        cls.nonaktif = TrainerMikroTik.objects.create(
            nama="Trainer Nonaktif", sertifikasi="MTCRE", aktif=False
        )

    def test_page_renders_with_template_and_key_sections(self):
        response = self.client.get(reverse("mikrotik_academy"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "program/mikrotik_academy.html")
        for text in (
            "MikroTik Academy",
            "MTCNA",
            "Roadmap Belajar",
            "Materi MTCNA",
            "Tanya Jawab",
        ):
            self.assertContains(response, text)
        self.assertContains(response, 'href="#roadmap"')
        self.assertContains(response, f'href="{reverse("kontak")}"')

    def test_lists_only_active_trainers_in_order(self):
        response = self.client.get(reverse("mikrotik_academy"))

        self.assertEqual(list(response.context["trainers"]), [self.aktif, self.aktif_kedua])
        self.assertContains(response, "Trainer Aktif")
        self.assertContains(response, "Trainer Kedua")
        self.assertNotContains(response, "Trainer Nonaktif")

    def test_shows_empty_state_when_no_active_trainer(self):
        TrainerMikroTik.objects.update(aktif=False)

        response = self.client.get(reverse("mikrotik_academy"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Belum ada data trainer.")

    def test_trainer_card_uses_photo_only_when_present(self):
        TrainerMikroTik.objects.all().delete()
        TrainerMikroTik.objects.create(nama="Tanpa Foto", sertifikasi="MTCNA")
        berfoto = TrainerMikroTik.objects.create(
            nama="Berfoto", sertifikasi="MTCNA", image="trainer_mikrotik/uji.jpg"
        )

        response = self.client.get(reverse("mikrotik_academy"))

        self.assertNotContains(response, 'alt="Foto Tanpa Foto"')
        self.assertContains(response, 'alt="Foto Berfoto"')
        self.assertContains(response, berfoto.image.url)
```

Di `otak_aplikasi/test_legacy_redirects.py`:

1. Hapus baris `"/mikrotik-academy": "/program-studi/",` dari `cases` pada `test_exact_legacy_routes_redirect_permanently`.
2. Tambah test:

```python
    def test_mikrotik_academy_page_is_not_legacy_redirect(self):
        response = self.client.get("/mikrotik-academy/")
        self.assertEqual(response.status_code, 200)
        response = self.client.get("/mikrotik-academy")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/mikrotik-academy/")
```

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_mikrotik_academy otak_aplikasi.test_legacy_redirects`

Expected: FAIL karena URL dan template belum ada; `/mikrotik-academy` masih redirect ke `/program-studi/`.

- [ ] **Step 3: Implementasi view, URL, middleware, dan template**

1. `otak_aplikasi/views.py`: tambah `TrainerMikroTik` ke import dari `.models`, lalu tambah view `mikrotik_academy(request)` sesuai Interfaces di dekat `program_studi`.
2. `otak_aplikasi/urls.py`: tambah route `mikrotik-academy/` sesuai Interfaces.
3. `otak_aplikasi/middleware.py`: hapus `"/mikrotik-academy": "/program-studi/",` dari `EXACT_REDIRECTS`.
4. Buat `otak_aplikasi/templates/program/mikrotik_academy.html` yang extends `layouts/base.html` dengan isi dan urutan bagian sesuai spec:
   - Judul halaman `MikroTik Academy - SMK Nurul Jadid` dan meta description.
   - Hero terang `bg-page` + `pattern-blueprint`: badge "MikroTik Academy · Jurusan TKJ", h1 "Belajar Jaringan, Raih Sertifikasi MTCNA", paragraf ringkas, tombol "Lihat Roadmap Belajar" ke `#roadmap`, tombol "Hubungi Sekolah" ke `{% url 'kontak' %}`, 4 kartu fakta: TKJ, MikroTik Trainer, Pelatihan MTCNA, Sertifikat MTCNA.
   - "Apa itu MikroTik Academy?" dengan paragraf, kotak "Untuk orang tua", dan 3 kartu: Sertifikasi MTCNA, Dibimbing Trainer, Praktik di Lab TKJ.
   - "Apa itu MTCNA?" dengan penjelasan singkat dan manfaat bagi siswa.
   - Section `id="roadmap"` berjudul "Roadmap Belajar": 4 tahap berurutan (Dasar Jaringan; Pengenalan RouterOS; Pendalaman MTCNA; Ujian dan Sertifikasi) dengan isi tiap tahap sesuai spec. Tampilkan sebagai flowchart tersambung di desktop dan vertikal di layar kecil.
   - "Materi MTCNA": 8 kartu bernomor 01–08 (Introduction, DHCP, Bridging, Routing, Wireless, Firewall, QoS, Tunnels) dengan deskripsi sesuai spec.
   - Bagian trainer: loop `{% for trainer in trainers %}`. Jika `trainer.image` ada, render `<img src="{{ trainer.image.url }}" alt="Foto {{ trainer.nama }}" ...>`; jika tidak, render ikon Material Symbols `person`. Tampilkan `{{ trainer.nama }}`, `{{ trainer.sertifikasi }}`, dan `{{ trainer.deskripsi }}` hanya jika tidak kosong. `{% empty %}` berisi pesan "Belum ada data trainer." dalam kotak putus-putus.
   - "Tanya Jawab": 5 `<details>` sesuai pertanyaan dan jawaban di spec.
   - Ajakan akhir `bg-primary` dengan tombol "Hubungi Sekolah" (`{% url 'kontak' %}`) dan "Lihat Program Studi" (`{% url 'program_studi' %}`).
   Gunakan token warna, font, ikon, dan bentuk yang sudah ada di `layouts/base.html`; jangan menambah klaim di luar fakta program.

- [ ] **Step 4: Jalankan test dan pastikan lulus**

Run: `env/bin/python manage.py test otak_aplikasi.test_mikrotik_academy otak_aplikasi.test_legacy_redirects`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/views.py otak_aplikasi/urls.py otak_aplikasi/middleware.py otak_aplikasi/test_legacy_redirects.py otak_aplikasi/test_mikrotik_academy.py otak_aplikasi/templates/program/mikrotik_academy.html
git commit -m "feat: tambah halaman MikroTik Academy"
```

---

### Task 3: Tautan Navbar Desktop dan Mobile

**Files:**
- Modify: `otak_aplikasi/templates/layouts/navbar.html`
- Modify: `otak_aplikasi/test_mikrotik_academy.py`

**Interfaces:**
- Dropdown Program desktop (`id="program-menu"`) dan mobile (`id="mobile-menu-program"`) masing-masing punya tautan "MikroTik Academy" ke `{% url 'mikrotik_academy' %}` setelah "Semua Program Studi", dengan ikon Material Symbols `hub`.

- [ ] **Step 1: Tulis test yang gagal**

Tambahkan di `MikroTikAcademyPageTests`:

```python
    def test_navbar_links_to_page_in_desktop_and_mobile_program_menus(self):
        response = self.client.get(reverse("home"))
        html = response.content.decode()

        link = f'href="{reverse("mikrotik_academy")}"'
        self.assertEqual(html.count(link), 2)
        self.assertGreaterEqual(html.count("MikroTik Academy"), 2)
```

- [ ] **Step 2: Jalankan test dan pastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_mikrotik_academy.MikroTikAcademyPageTests.test_navbar_links_to_page_in_desktop_and_mobile_program_menus`

Expected: FAIL karena jumlah tautan 0.

- [ ] **Step 3: Tambah tautan navbar**

Di `otak_aplikasi/templates/layouts/navbar.html`:

1. Desktop: tepat setelah anchor "Semua Program Studi" di `#program-menu`, tambah anchor ke `{% url 'mikrotik_academy' %}` dengan ikon `hub` dan teks "MikroTik Academy", memakai kelas yang sama dengan tautan lain di dropdown.
2. Mobile: tepat setelah anchor "Semua Program Studi" di `#mobile-menu-program`, tambah anchor yang sama dengan gaya tautan mobile (minimal `flex items-center gap-2 px-4 py-3 text-sm font-medium ...`).

- [ ] **Step 4: Jalankan test dan pastikan lulus**

Run: `env/bin/python manage.py test otak_aplikasi.test_mikrotik_academy`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/templates/layouts/navbar.html otak_aplikasi/test_mikrotik_academy.py
git commit -m "feat: tambah tautan MikroTik Academy di navbar"
```

---

### Task 4: Verifikasi Menyeluruh dan Migrasi Database Development

**Files:**
- Tidak ada file baru.

- [ ] **Step 1: Jalankan pemeriksaan Django**

```bash
env/bin/python manage.py check
env/bin/python manage.py makemigrations --check --dry-run
```

Expected: `System check identified no issues` dan `No changes detected`.

- [ ] **Step 2: Jalankan seluruh test aplikasi**

```bash
env/bin/python manage.py test otak_aplikasi
```

Expected: semua test lulus. Perbaiki kegagalan yang terkait perubahan; jangan ubah perilaku di luar spec.

- [ ] **Step 3: Backup database development**

Jangan pakai `DJANGO_SETTINGS_MODULE=web_smknj.production_settings`. Jalankan skrip Python `pymysql` ini dengan `env/bin/python`:

```python
import datetime, pymysql

conn = pymysql.connect(
    host="127.0.0.1", port=3306, user="root", password="",
    database="smknj", charset="utf8mb4",
)
ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
path = f"/tmp/opencode/backup_smknj_{ts}.sql"
with conn.cursor() as cur, open(path, "w", encoding="utf-8") as f:
    cur.execute("SHOW TABLES")
    tables = [row[0] for row in cur.fetchall()]
    for table in tables:
        cur.execute(f"SHOW CREATE TABLE `{table}`")
        f.write(f"DROP TABLE IF EXISTS `{table}`;\n{cur.fetchone()[1]};\n")
        cur.execute(f"SELECT * FROM `{table}`")
        cols = [d[0] for d in cur.description]
        for row in cur.fetchall():
            vals = []
            for v in row:
                if v is None:
                    vals.append("NULL")
                elif isinstance(v, (int, float)):
                    vals.append(str(v))
                else:
                    vals.append(conn.escape(v))
            quoted_cols = ", ".join(f"`{c}`" for c in cols)
            f.write(f"INSERT INTO `{table}` ({quoted_cols}) VALUES ({', '.join(vals)});\n")
print(path)
```

Periksa file backup ada dan berisi:

```bash
latest=$(ls -t /tmp/opencode/backup_smknj_*.sql | head -1)
ls -l "$latest"
grep -c "CREATE TABLE" "$latest"
```

Expected: file terbaru ada dan jumlah `CREATE TABLE` lebih dari 0.

- [ ] **Step 4: Jalankan migrasi development dan verifikasi**

```bash
env/bin/python manage.py migrate
env/bin/python manage.py showmigrations otak_aplikasi | tail -5
env/bin/python manage.py shell -c "from otak_aplikasi.models import TrainerMikroTik; print(TrainerMikroTik.objects.count())"
```

Expected: migrasi `0043_trainermikrotik` tercentang, dan jumlah trainer `0` (database nyata tetap kosong sampai admin mengisi).

- [ ] **Step 5: Uji halaman lokal**

Jika server lokal di `127.0.0.1:8000` berjalan:

```bash
curl --noproxy '*' -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/mikrotik-academy/
```

Expected: `200`. Jika server belum berjalan, jalankan `env/bin/python manage.py runserver 127.0.0.1:8000` sementara lalu ulangi.

Periksa manual di browser: halaman terbuka, bagian roadmap dan materi tampil, trainer kosong menampilkan "Belum ada data trainer.", navigasi menuju `/mikrotik-academy/` ada di menu Program desktop dan mobile.

- [ ] **Step 6: Periksa status Git**

```bash
git status --short
```

Expected: tidak ada file pekerjaan yang belum di-commit. Hanya `.serena/`, `.superpowers/`, `AGENTS.md`, dan `docs/agents/` yang tetap untracked.
