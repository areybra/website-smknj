# Jadwal Harian Kelas Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Menambahkan jadwal pelajaran per kelas yang bisa dicek siswa di halaman Informasi dan tampil sebagai jadwal hari ini di beranda.

**Architecture:** Simpan kelas dan jadwal terstruktur di dua model baru, kelola lewat Admin dengan inline per kelas, lalu tampilkan lewat view server-side dengan filter kelas dan hari. Beranda menyimpan data kelas dan seluruh jadwal di cache, tetapi memilih kelas dan hari di luar cache agar pergantian hari tetap akurat.

**Tech Stack:** Django, template Django, Tailwind CSS yang sudah dipakai proyek, Material Symbols, Django TestCase.

**Spec:** `docs/superpowers/specs/2026-12-24-jadwal-kelas-design.md`

## Global Constraints
- Jangan commit atau push sampai pengguna meminta.
- Jangan commit `docs/superpowers/`, `deploy.env`, `web_smknj/local_settings.py`, `media/`, `*.sql`, atau artefak sementara.
- Gunakan `env/bin/python` untuk semua perintah Django.
- Teks UI berbahasa Indonesia, tanpa em dash, tanpa `href="#"`, dan tanpa data karangan.
- Hari dan waktu memakai zona waktu Asia/Jakarta.
- Reuse `MataPelajaran`, `StaffDanGuru`, pola navbar, dan gaya UI yang sudah ada.

## Review Focus
- Jadwal memakai rentang setengah terbuka: jadwal bersambung boleh, jadwal beririsan harus ditolak. Test ada di Task 1.
- Guru yang sama tidak boleh mengajar dua kelas pada rentang waktu beririsan di hari yang sama. Test ada di Task 1.
- Kelas nonaktif tidak muncul di halaman publik dan beranda; parameter `kelas` atau `hari` yang tidak valid tidak boleh error. Test ada di Task 3 dan Task 4.
- Saat cache beranda masih aktif dan hari berganti, beranda harus menampilkan jadwal hari yang baru. Test ada di Task 4.
- Parameter kelas di beranda hanya memengaruhi response request itu dan tidak mencemari cache untuk request lain. Test ada di Task 4.

---

### Task 1: Model Kelas, JadwalPelajaran, dan Validasi

**Files:**
- Modify: `otak_aplikasi/models.py`
- Create: `otak_aplikasi/migrations/0028_kelas_jadwalpelajaran.py` (nama file mengikuti hasil `makemigrations`)
- Modify: `otak_aplikasi/tests.py`

**Interfaces:**
- Consumes: `Jurusan`, `MataPelajaran`, `StaffDanGuru` yang sudah ada.
- Produces:
  - `Kelas` dengan field `nama`, `tingkat`, `jurusan`, `aktif`, `urutan`, `created_at`, `updated_at`; `TINGKAT_CHOICES`; related name `kelas` dari `Jurusan`.
  - `JadwalPelajaran` dengan field `kelas`, `hari`, `jam_mulai`, `jam_selesai`, `mata_pelajaran`, `guru`; `HARI_CHOICES`; related name `jadwal` dari `Kelas`; related name `jadwal_pelajaran` dari `MataPelajaran` dan `StaffDanGuru`.
  - `JadwalPelajaran.clean()` memvalidasi urutan jam, bentrok kelas, dan bentrok guru.

- [ ] **Step 1: Tulis test model yang gagal**

Tambahkan import `MataPelajaran`, `Kelas`, `JadwalPelajaran` dari `.models` di `otak_aplikasi/tests.py`, lalu tambahkan:

```python
class JadwalPelajaranModelTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        self.kelas = Kelas.objects.create(nama="X RPL 1", tingkat="X", jurusan=self.jurusan)
        self.kelas_lain = Kelas.objects.create(nama="XI RPL 1", tingkat="XI", jurusan=self.jurusan)
        self.mapel = MataPelajaran.objects.create(nama="Matematika")
        self.guru = StaffDanGuru.objects.create(
            nama="Guru Uji",
            jabatan="Guru",
            deskripsi="",
            pendidikan="S1",
        )
        self.jadwal = JadwalPelajaran.objects.create(
            kelas=self.kelas,
            hari="Senin",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 0),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )

    def test_jam_selesai_harus_setelah_jam_mulai(self):
        jadwal = JadwalPelajaran(
            kelas=self.kelas,
            hari="Selasa",
            jam_mulai=time(9, 0),
            jam_selesai=time(9, 0),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )

        with self.assertRaises(ValidationError):
            jadwal.full_clean()

    def test_jadwal_bentrok_di_kelas_yang_sama_ditolak(self):
        jadwal = JadwalPelajaran(
            kelas=self.kelas,
            hari="Senin",
            jam_mulai=time(7, 30),
            jam_selesai=time(8, 30),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )

        with self.assertRaises(ValidationError):
            jadwal.full_clean()

    def test_jadwal_bersambung_dan_hari_berbeda_diizinkan(self):
        bersambung = JadwalPelajaran(
            kelas=self.kelas,
            hari="Senin",
            jam_mulai=time(8, 0),
            jam_selesai=time(9, 0),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )
        hari_lain = JadwalPelajaran(
            kelas=self.kelas,
            hari="Selasa",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 0),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )

        bersambung.full_clean()
        hari_lain.full_clean()

    def test_guru_bentrok_di_kelas_lain_ditolak(self):
        jadwal = JadwalPelajaran(
            kelas=self.kelas_lain,
            hari="Senin",
            jam_mulai=time(7, 15),
            jam_selesai=time(8, 15),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )

        with self.assertRaises(ValidationError):
            jadwal.full_clean()
```

Pastikan `from datetime import time` dan `ValidationError` sudah diimpor di test.

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests.JadwalPelajaranModelTests --verbosity=1 --noinput`
Expected: FAIL karena `Kelas` dan `JadwalPelajaran` belum ada.

- [ ] **Step 3: Implementasikan model dan validasi**

Tambahkan setelah `MataPelajaran` di `otak_aplikasi/models.py`:

```python
class Kelas(models.Model):
    TINGKAT_CHOICES = [
        ('X', 'X'),
        ('XI', 'XI'),
        ('XII', 'XII'),
    ]

    nama = models.CharField(max_length=100, unique=True)
    tingkat = models.CharField(max_length=3, choices=TINGKAT_CHOICES)
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='kelas')
    aktif = models.BooleanField(default=True)
    urutan = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = 'Kelas'
        verbose_name_plural = 'Kelas'
        ordering = ('tingkat', 'urutan', 'nama')


class JadwalPelajaran(models.Model):
    HARI_CHOICES = [
        ('Senin', 'Senin'),
        ('Selasa', 'Selasa'),
        ('Rabu', 'Rabu'),
        ('Kamis', 'Kamis'),
        ('Jumat', 'Jumat'),
        ('Sabtu', 'Sabtu'),
    ]

    kelas = models.ForeignKey(Kelas, on_delete=models.CASCADE, related_name='jadwal')
    hari = models.CharField(max_length=10, choices=HARI_CHOICES)
    jam_mulai = models.TimeField()
    jam_selesai = models.TimeField()
    mata_pelajaran = models.ForeignKey(
        MataPelajaran,
        on_delete=models.PROTECT,
        related_name='jadwal_pelajaran',
    )
    guru = models.ForeignKey(
        StaffDanGuru,
        on_delete=models.PROTECT,
        related_name='jadwal_pelajaran',
    )

    def clean(self):
        errors = {}
        if self.jam_mulai and self.jam_selesai and self.jam_selesai <= self.jam_mulai:
            errors['jam_selesai'] = 'Jam selesai harus lebih besar dari jam mulai.'

        if self.kelas_id and self.hari and self.jam_mulai and self.jam_selesai:
            bentrok = JadwalPelajaran.objects.filter(
                kelas_id=self.kelas_id,
                hari=self.hari,
                jam_mulai__lt=self.jam_selesai,
                jam_selesai__gt=self.jam_mulai,
            )
            if self.pk:
                bentrok = bentrok.exclude(pk=self.pk)
            if bentrok.exists():
                errors['jam_mulai'] = 'Jadwal bentrok dengan jadwal lain di kelas ini.'

        if self.guru_id and self.hari and self.jam_mulai and self.jam_selesai:
            bentrok_guru = JadwalPelajaran.objects.filter(
                guru_id=self.guru_id,
                hari=self.hari,
                jam_mulai__lt=self.jam_selesai,
                jam_selesai__gt=self.jam_mulai,
            )
            if self.pk:
                bentrok_guru = bentrok_guru.exclude(pk=self.pk)
            if bentrok_guru.exists():
                errors['guru'] = 'Guru sudah memiliki jadwal di kelas lain pada jam tersebut.'

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.kelas.nama} - {self.hari} {self.jam_mulai:%H:%M}-{self.jam_selesai:%H:%M}"

    class Meta:
        verbose_name = 'Jadwal Pelajaran'
        verbose_name_plural = 'Jadwal Pelajaran'
        ordering = ('hari', 'jam_mulai', 'id')
```

- [ ] **Step 4: Buat migrasi**

Run: `env/bin/python manage.py makemigrations otak_aplikasi`
Expected: migrasi baru untuk `Kelas` dan `JadwalPelajaran` dibuat.

- [ ] **Step 5: Jalankan test model**

Run: `env/bin/python manage.py test otak_aplikasi.tests.JadwalPelajaranModelTests --verbosity=1 --noinput`
Expected: semua test PASS.

---

### Task 2: Admin Kelas dengan Jadwal Inline

**Files:**
- Modify: `otak_aplikasi/admin.py`
- Modify: `otak_aplikasi/tests.py`

**Interfaces:**
- Consumes: `Kelas`, `JadwalPelajaran` dari Task 1.
- Produces: `JadwalPelajaranInline` dan `KelasAdmin` terdaftar di `admin.site`.

- [ ] **Step 1: Tulis test admin yang gagal**

Tambahkan ke `otak_aplikasi/tests.py`:

```python
class KelasAdminTests(BaseTest):
    def test_kelas_terdaftar_dengan_inline_jadwal(self):
        from .admin import JadwalPelajaranInline, KelasAdmin

        self.assertTrue(admin.site.is_registered(Kelas))
        self.assertIn(JadwalPelajaranInline, KelasAdmin.inlines)
        self.assertEqual(
            JadwalPelajaranInline.fields,
            ("hari", "jam_mulai", "jam_selesai", "mata_pelajaran", "guru"),
        )
```

Import `Kelas` dari `.models` di bagian atas test.

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests.KelasAdminTests --verbosity=1 --noinput`
Expected: FAIL karena admin kelas belum ada.

- [ ] **Step 3: Implementasikan admin**

Import `Kelas` dan `JadwalPelajaran` dari `.models` di `otak_aplikasi/admin.py`, lalu tambahkan setelah `MataPelajaranAdmin`:

```python
class JadwalPelajaranInline(admin.TabularInline):
    model = JadwalPelajaran
    extra = 0
    fields = ("hari", "jam_mulai", "jam_selesai", "mata_pelajaran", "guru")
    autocomplete_fields = ("mata_pelajaran", "guru")
    ordering = ("hari", "jam_mulai")


@admin.register(Kelas)
class KelasAdmin(admin.ModelAdmin):
    list_display = ("nama", "tingkat", "jurusan", "aktif", "urutan")
    list_filter = ("tingkat", "jurusan", "aktif")
    list_editable = ("aktif", "urutan")
    search_fields = ("nama", "jurusan__nama")
    autocomplete_fields = ("jurusan",)
    inlines = [JadwalPelajaranInline]
    fields = ("nama", "tingkat", "jurusan", "aktif", "urutan")
```

- [ ] **Step 4: Jalankan test admin**

Run: `env/bin/python manage.py test otak_aplikasi.tests.KelasAdminTests --verbosity=1 --noinput`
Expected: PASS.

---

### Task 3: Halaman Publik Jadwal Kelas dan Menu Informasi

**Files:**
- Modify: `otak_aplikasi/urls.py`
- Modify: `otak_aplikasi/views.py`
- Create: `otak_aplikasi/templates/jadwal_kelas/jadwal_kelas.html`
- Modify: `otak_aplikasi/templates/layouts/navbar.html`
- Modify: `otak_aplikasi/tests.py`

**Interfaces:**
- Consumes: `Kelas`, `JadwalPelajaran` dari Task 1.
- Produces:
  - URL `jadwal_kelas` di `/jadwal-kelas/`.
  - `HARI_INDONESIA = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']`.
  - `HARI_PELAJARAN = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu']`.
  - `get_hari_ini() -> str`.
  - `select_kelas(kelas_list, kelas_id) -> Kelas | None`.
  - Context view: `kelas_list`, `selected_kelas`, `hari_list`, `hari_terpilih`, `hari_ini`, `jadwal_list`.

- [ ] **Step 1: Tulis test halaman jadwal yang gagal**

Tambahkan import `datetime`, `ZoneInfo`, `patch` di bagian atas `otak_aplikasi/tests.py`, lalu tambahkan:

```python
class JadwalKelasPageTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        self.kelas = Kelas.objects.create(nama="X RPL 1", tingkat="X", jurusan=self.jurusan)
        self.kelas_lain = Kelas.objects.create(nama="XI RPL 1", tingkat="XI", jurusan=self.jurusan)
        self.kelas_nonaktif = Kelas.objects.create(
            nama="XII RPL Lama",
            tingkat="XII",
            jurusan=self.jurusan,
            aktif=False,
        )
        self.mapel = MataPelajaran.objects.create(nama="Matematika")
        self.mapel_lain = MataPelajaran.objects.create(nama="Bahasa Indonesia")
        self.guru = StaffDanGuru.objects.create(
            nama="Guru Matematika",
            jabatan="Guru",
            deskripsi="",
            pendidikan="S1",
        )
        self.guru_lain = StaffDanGuru.objects.create(
            nama="Guru Bahasa",
            jabatan="Guru",
            deskripsi="",
            pendidikan="S1",
        )
        self.jadwal = JadwalPelajaran.objects.create(
            kelas=self.kelas,
            hari="Senin",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 30),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )
        self.jadwal_lain = JadwalPelajaran.objects.create(
            kelas=self.kelas_lain,
            hari="Selasa",
            jam_mulai=time(9, 0),
            jam_selesai=time(10, 0),
            mata_pelajaran=self.mapel_lain,
            guru=self.guru_lain,
        )

    def test_halaman_jadwal_menampilkan_kelas_mapel_guru_dan_jam(self):
        response = self.client.get(
            reverse("jadwal_kelas"),
            {"kelas": self.kelas.id, "hari": "Senin"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_kelas"], self.kelas)
        self.assertContains(response, "X RPL 1")
        self.assertContains(response, "Matematika")
        self.assertContains(response, "Guru Matematika")
        self.assertContains(response, "07:00")
        self.assertContains(response, "08:30")
        self.assertNotContains(response, "XII RPL Lama")

    def test_halaman_jadwal_menyaring_kelas_dan_hari(self):
        response = self.client.get(
            reverse("jadwal_kelas"),
            {"kelas": self.kelas.id, "hari": "Selasa"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Matematika")
        self.assertContains(response, "Belum ada jadwal")

        response_lain = self.client.get(
            reverse("jadwal_kelas"),
            {"kelas": self.kelas_lain.id, "hari": "Selasa"},
        )
        self.assertContains(response_lain, "Bahasa Indonesia")
        self.assertContains(response_lain, "Guru Bahasa")

    def test_default_hari_mengikuti_waktu_jakarta(self):
        waktu_senin = datetime(2026, 12, 21, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_senin):
            response = self.client.get(reverse("jadwal_kelas"), {"kelas": self.kelas.id})

        self.assertEqual(response.context["hari_terpilih"], "Senin")
        self.assertContains(response, "Matematika")

    def test_parameter_tidak_valid_tidak_error(self):
        waktu_senin = datetime(2026, 12, 21, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_senin):
            response = self.client.get(
                reverse("jadwal_kelas"),
                {"kelas": "999999", "hari": "Libur"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_kelas"], self.kelas)
        self.assertEqual(response.context["hari_terpilih"], "Senin")

    def test_halaman_jadwal_menampilkan_pesan_kosong(self):
        Kelas.objects.all().delete()

        response = self.client.get(reverse("jadwal_kelas"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Belum ada kelas aktif")

    def test_navbar_menautkan_jadwal_kelas(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, 'href="/jadwal-kelas/"')
```

Pastikan `Kelas`, `JadwalPelajaran`, `MataPelajaran` sudah diimpor dari `.models`.

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests.JadwalKelasPageTests --verbosity=1 --noinput`
Expected: FAIL karena route dan view belum ada.

- [ ] **Step 3: Implementasikan helper dan view**

Di `otak_aplikasi/views.py`, import `Kelas` dan `JadwalPelajaran` dari `.models`. Tambahkan helper module-level:

```python
HARI_INDONESIA = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
HARI_PELAJARAN = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu']


def get_hari_ini():
    return HARI_INDONESIA[timezone.localtime().weekday()]


def select_kelas(kelas_list, kelas_id):
    for kelas in kelas_list:
        if str(kelas.pk) == str(kelas_id):
            return kelas
    return kelas_list[0] if kelas_list else None
```

Tambahkan view:

```python
def jadwal_kelas(request):
    kelas_list = list(
        Kelas.objects.filter(aktif=True)
        .select_related('jurusan')
        .order_by('tingkat', 'urutan', 'nama')
    )
    selected_kelas = select_kelas(kelas_list, request.GET.get('kelas'))
    hari_ini = get_hari_ini()
    hari_terpilih = request.GET.get('hari')
    if hari_terpilih not in HARI_PELAJARAN:
        hari_terpilih = hari_ini if hari_ini in HARI_PELAJARAN else 'Senin'

    jadwal_list = []
    if selected_kelas:
        jadwal_list = list(
            selected_kelas.jadwal.filter(hari=hari_terpilih)
            .select_related('mata_pelajaran', 'guru')
            .order_by('jam_mulai', 'id')
        )

    context = {
        'kelas_list': kelas_list,
        'selected_kelas': selected_kelas,
        'hari_list': HARI_PELAJARAN,
        'hari_terpilih': hari_terpilih,
        'hari_ini': hari_ini,
        'jadwal_list': jadwal_list,
    }
    return render(request, 'jadwal_kelas/jadwal_kelas.html', context)
```

- [ ] **Step 4: Tambahkan URL**

Di `otak_aplikasi/urls.py`, tambahkan:

```python
path('jadwal-kelas/', views.jadwal_kelas, name='jadwal_kelas'),
```

- [ ] **Step 5: Buat template halaman jadwal**

Buat `otak_aplikasi/templates/jadwal_kelas/jadwal_kelas.html` yang mengikuti `layouts/base.html`, dengan:
- Header halaman berjudul `Jadwal Kelas` dan deskripsi singkat.
- Daftar tautan kelas aktif dari `kelas_list`, tautan memakai `{% url 'jadwal_kelas' %}?kelas={{ kelas.id }}&amp;hari={{ hari_terpilih }}`, selected memakai `aria-current="page"`.
- Tab hari dari `hari_list`, tautan memakai `?kelas={{ selected_kelas.id }}&amp;hari={{ hari }}`, selected memakai `aria-current="page"`, dan penanda `Hari ini` bila `hari == hari_ini`.
- Jika `selected_kelas` ada, tampilkan `selected_kelas.nama` dan `selected_kelas.jurusan.nama`.
- Jika `jadwal_list` ada, tampilkan baris responsif berisi `{{ jadwal.jam_mulai|time:"H:i" }} - {{ jadwal.jam_selesai|time:"H:i" }}`, `{{ jadwal.mata_pelajaran.nama }}`, dan `{{ jadwal.guru.nama }}`.
- Jika `kelas_list` kosong, tampilkan `Belum ada kelas aktif.`
- Jika `selected_kelas` ada tetapi `jadwal_list` kosong, tampilkan `Belum ada jadwal untuk kelas ini pada hari {{ hari_terpilih }}.`

Gunakan kelas Tailwind yang sudah konsisten dengan halaman publik lain, tanpa `href="#"` dan tanpa em dash.

- [ ] **Step 6: Tambahkan tautan navbar**

Di `otak_aplikasi/templates/layouts/navbar.html`, tambahkan tautan `Jadwal Kelas` dengan ikon `calendar_month` di dropdown desktop Informasi dan dropdown mobile Informasi, memakai `{% url 'jadwal_kelas' %}`.

- [ ] **Step 7: Jalankan test halaman jadwal**

Run: `env/bin/python manage.py test otak_aplikasi.tests.JadwalKelasPageTests --verbosity=1 --noinput`
Expected: semua test PASS.

---

### Task 4: Jadwal Hari Ini di Beranda dan Reset Cache

**Files:**
- Modify: `otak_aplikasi/signals.py`
- Modify: `otak_aplikasi/views.py`
- Modify: `otak_aplikasi/templates/index.html`
- Modify: `otak_aplikasi/tests.py`

**Interfaces:**
- Consumes: `Kelas`, `JadwalPelajaran`, `get_hari_ini()`, `select_kelas()` dari Task 1 dan Task 3.
- Produces:
  - Context beranda: `kelas_jadwal_list`, `jadwal_kelas_terpilih`, `jadwal_hari_ini`, `jadwal_hari_ini_nama`.
  - Signal cache clear untuk `Kelas` dan `JadwalPelajaran`.

- [ ] **Step 1: Tulis test beranda yang gagal**

Tambahkan ke `otak_aplikasi/tests.py`:

```python
class JadwalKelasHomepageTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        self.kelas = Kelas.objects.create(nama="X RPL 1", tingkat="X", jurusan=self.jurusan)
        self.kelas_lain = Kelas.objects.create(nama="XI RPL 1", tingkat="XI", jurusan=self.jurusan)
        self.mapel_senin = MataPelajaran.objects.create(nama="Matematika")
        self.mapel_selasa = MataPelajaran.objects.create(nama="Bahasa Indonesia")
        self.guru = StaffDanGuru.objects.create(
            nama="Guru Matematika",
            jabatan="Guru",
            deskripsi="",
            pendidikan="S1",
        )
        self.guru_lain = StaffDanGuru.objects.create(
            nama="Guru Bahasa",
            jabatan="Guru",
            deskripsi="",
            pendidikan="S1",
        )
        self.jadwal_senin = JadwalPelajaran.objects.create(
            kelas=self.kelas,
            hari="Senin",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 30),
            mata_pelajaran=self.mapel_senin,
            guru=self.guru,
        )
        self.jadwal_selasa = JadwalPelajaran.objects.create(
            kelas=self.kelas,
            hari="Selasa",
            jam_mulai=time(9, 0),
            jam_selesai=time(10, 0),
            mata_pelajaran=self.mapel_selasa,
            guru=self.guru_lain,
        )
        self.jadwal_lain = JadwalPelajaran.objects.create(
            kelas=self.kelas_lain,
            hari="Senin",
            jam_mulai=time(10, 0),
            jam_selesai=time(11, 0),
            mata_pelajaran=self.mapel_selasa,
            guru=self.guru_lain,
        )

    def test_beranda_menampilkan_jadwal_hari_ini(self):
        waktu_senin = datetime(2026, 12, 21, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_senin):
            response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jadwal Hari Ini")
        self.assertContains(response, "Matematika")
        self.assertContains(response, "Guru Matematika")
        self.assertContains(response, "07:00")
        self.assertNotContains(response, "Bahasa Indonesia")

    def test_beranda_mengganti_kelas_lewat_parameter(self):
        waktu_senin = datetime(2026, 12, 21, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_senin):
            response_awal = self.client.get(reverse("home"))
            response_lain = self.client.get(reverse("home"), {"kelas": self.kelas_lain.id})
            response_ulang = self.client.get(reverse("home"))

        self.assertContains(response_awal, "Matematika")
        self.assertEqual(response_lain.context["jadwal_kelas_terpilih"], self.kelas_lain)
        self.assertContains(response_lain, "Bahasa Indonesia")
        self.assertContains(response_lain, "Guru Bahasa")
        self.assertNotContains(response_lain, "Guru Matematika")
        self.assertContains(response_ulang, "Matematika")
        self.assertNotContains(response_ulang, "Guru Bahasa")
        self.assertEqual(response_ulang.context["jadwal_kelas_terpilih"], self.kelas)

    def test_pergantian_hari_tetap_benar_saat_cache_aktif(self):
        waktu_senin = datetime(2026, 12, 21, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        waktu_selasa = datetime(2026, 12, 22, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))

        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_senin):
            response_senin = self.client.get(reverse("home"))
        self.assertContains(response_senin, "Matematika")

        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_selasa):
            response_selasa = self.client.get(reverse("home"))
        self.assertContains(response_selasa, "Bahasa Indonesia")
        self.assertNotContains(response_selasa, "Matematika")

    def test_beranda_menampilkan_pesan_kosong_jadwal(self):
        waktu_senin = datetime(2026, 12, 21, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        self.jadwal_senin.delete()
        self.jadwal_lain.delete()

        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_senin):
            response = self.client.get(reverse("home"))

        self.assertContains(response, "Belum ada jadwal untuk kelas ini pada hari Senin.")

    def test_perubahan_kelas_dan_jadwal_menghapus_cache_beranda(self):
        cache.set("beranda_data", {"uji": True}, 3600)
        Kelas.objects.create(nama="XII RPL 1", tingkat="XII", jurusan=self.jurusan)
        self.assertIsNone(cache.get("beranda_data"))

        cache.set("beranda_data", {"uji": True}, 3600)
        JadwalPelajaran.objects.create(
            kelas=self.kelas_lain,
            hari="Rabu",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 0),
            mata_pelajaran=self.mapel_senin,
            guru=self.guru,
        )
        self.assertIsNone(cache.get("beranda_data"))
```

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.tests.JadwalKelasHomepageTests --verbosity=1 --noinput`
Expected: FAIL karena beranda belum memuat jadwal dan signal belum terdaftar.

- [ ] **Step 3: Tambahkan signal cache**

Di `otak_aplikasi/signals.py`, import `Kelas` dan `JadwalPelajaran`, lalu tambahkan receiver:

```python
@receiver([post_save, post_delete], sender=Kelas)
@receiver([post_save, post_delete], sender=JadwalPelajaran)
```

Tempelkan dekorator tersebut bersama dekorator receiver lain di atas `invalidate_cache`.

- [ ] **Step 4: Perbarui view beranda**

Di `otak_aplikasi/views.py`, di dalam blok cache miss `beranda`, tambahkan prefetch dan query:

```python
prefetch_jadwal = Prefetch(
    'jadwal',
    queryset=JadwalPelajaran.objects.select_related('mata_pelajaran', 'guru').order_by('jam_mulai', 'id'),
    to_attr='semua_jadwal',
)
kelas_jadwal_list = list(
    Kelas.objects.filter(aktif=True)
    .select_related('jurusan')
    .prefetch_related(prefetch_jadwal)
    .order_by('tingkat', 'urutan', 'nama')
)
```

Tambahkan `'kelas_jadwal_list': kelas_jadwal_list` ke context cache.

Setelah `if cached_data: ... else: ...`, sebelum render, salin context dan hitung jadwal per request:

```python
context = dict(context)
kelas_jadwal_list = context.get('kelas_jadwal_list', [])
jadwal_kelas_terpilih = select_kelas(kelas_jadwal_list, request.GET.get('kelas'))
jadwal_hari_ini_nama = get_hari_ini()
jadwal_hari_ini = []
if jadwal_kelas_terpilih:
    jadwal_hari_ini = [
        jadwal
        for jadwal in jadwal_kelas_terpilih.semua_jadwal
        if jadwal.hari == jadwal_hari_ini_nama
    ]
context.update({
    'kelas_jadwal_list': kelas_jadwal_list,
    'jadwal_kelas_terpilih': jadwal_kelas_terpilih,
    'jadwal_hari_ini': jadwal_hari_ini,
    'jadwal_hari_ini_nama': jadwal_hari_ini_nama,
})
```

Pastikan cabang cache hit dan cache miss sama-sama melewati perhitungan ini, dan `context` tidak mengubah objek cache.

- [ ] **Step 5: Tambahkan bagian Jadwal Hari Ini di beranda**

Di `otak_aplikasi/templates/index.html`, tambahkan section `id="jadwal-kelas"` setelah section `pengumuman` dan sebelum section `berita`:
- Eyebrow `Jadwal Kelas`, heading `Jadwal Hari Ini`.
- Deskripsi singkat yang menyebut hari `{{ jadwal_hari_ini_nama }}`.
- Jika `kelas_jadwal_list` ada, tampilkan tautan pilihan kelas ke `{% url 'home' %}?kelas={{ kelas.id }}#jadwal-kelas`, selected memakai `aria-current="page"`.
- Jika `kelas_jadwal_list` ada dan `jadwal_hari_ini` ada, tampilkan baris jam, mata pelajaran, dan guru.
- Jika `kelas_jadwal_list` kosong, tampilkan `Jadwal kelas belum tersedia.`
- Jika `jadwal_hari_ini` kosong, tampilkan `Belum ada jadwal untuk kelas ini pada hari {{ jadwal_hari_ini_nama }}.`
- Tautan `Lihat Semua Jadwal` ke `{% url 'jadwal_kelas' %}`.

- [ ] **Step 6: Jalankan test beranda**

Run: `env/bin/python manage.py test otak_aplikasi.tests.JadwalKelasHomepageTests --verbosity=1 --noinput`
Expected: semua test PASS.

---

### Task 5: Verifikasi Menyeluruh dan Browser

**Files:**
- Tidak ada file produk baru.
- Bersihkan data uji sementara setelah verifikasi.

**Interfaces:**
- Consumes: semua implementasi Task 1 sampai Task 4.

- [ ] **Step 1: Jalankan pemeriksaan Django**

Run: `env/bin/python manage.py check`
Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 2: Jalankan seluruh test aplikasi**

Run: `env/bin/python manage.py test otak_aplikasi --verbosity=0 --noinput`
Expected: semua test PASS.

- [ ] **Step 3: Periksa whitespace diff**

Run: `git diff --check`
Expected: tidak ada output error.

- [ ] **Step 4: Verifikasi desktop dan mobile di browser**

Buat data sementara satu kelas dan dua jadwal pada hari yang berbeda. Jalankan server lokal, lalu cek dengan Playwright:
- `/jadwal-kelas/` di desktop 1366x900 dan mobile 390x844: pilih kelas, ganti hari, pastikan jam, mapel, dan guru tampil, tidak ada overflow horizontal, dan tombol mudah dijangkau.
- `/` di desktop dan mobile: section `Jadwal Hari Ini` tampil, pilihan kelas berfungsi, jadwal hari aktif tampil, tautan `Lihat Semua Jadwal` menuju halaman jadwal.
- Ambil screenshot bukti, lalu hapus data sementara yang dibuat dan hentikan server verifikasi.

Expected: tidak ada overflow, tidak ada error console, dan semua teks terbaca.
