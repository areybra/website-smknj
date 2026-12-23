from django.contrib import admin
from django.contrib.auth.models import User
from django.core import checks
from django.test import RequestFactory, TestCase
from django.urls import reverse

from .admin import MitraIndustriInline
from .models import (
    FasilitasLab,
    GaleriFoto,
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    KontakSosial,
    Layanan,
    MataPelajaran,
    MitraIndustri,
    Pengumuman,
    SchoolStatistics,
    StaffDanGuru,
    StrukturSekolah,
    categoryPengumuman,
    ektra,
    ektraCategory,
    news,
    newsCategory,
)


class AdminTestDataMixin:
    @classmethod
    def create_minimal_data(cls):
        cls.kategori_berita = newsCategory.objects.create(name="Umum")
        cls.berita = news.objects.create(title="Berita Uji", category=cls.kategori_berita)
        cls.kategori_ektra = ektraCategory.objects.create(name="Olahraga")
        cls.ekstrakurikuler = ektra.objects.create(
            title="Futsal",
            pembina="Dimas",
            lokasi="Lapangan",
            jadwal="15.00 - 17.00",
            hari="Jumat",
            type_ektra="Wajib",
            tahun=2026,
            category=cls.kategori_ektra,
        )
        cls.jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        cls.mitra = MitraIndustri.objects.create(jurusan=cls.jurusan, nama="PT Uji")
        cls.galeri = GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.HERO,
            jurusan=cls.jurusan,
            foto="galeri/uji.jpg",
        )
        cls.talent = GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.CUTOUT,
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
            foto="galeri/talent.png",
        )
        cls.kontak = KontakSosial.objects.create(nama="WhatsApp", url="https://wa.me/1")
        cls.kategori_pengumuman = categoryPengumuman.objects.create(nama="Umum")
        cls.pengumuman = Pengumuman.objects.create(
            judul="Pengumuman Uji", category=cls.kategori_pengumuman, penting=True
        )
        cls.guru = StaffDanGuru.objects.create(
            nama="Guru Uji", jabatan="Guru", deskripsi="-", pendidikan="S1"
        )
        cls.mata_pelajaran = MataPelajaran.objects.create(nama="Matematika")
        cls.lab = FasilitasLab.objects.create(
            jurusan=cls.jurusan, nama_lab="Lab RPL", deskripsi="Laboratorium uji"
        )
        cls.statistik = SchoolStatistics.objects.create()
        cls.layanan = Layanan.objects.create(nama="Layanan Uji")
        cls.identitas = IdentitasSekolah.objects.create(nama="SMK Nurul Jadid")
        cls.alumni = KataAlumni.objects.create(nama="Alumni Uji", pesan="Pesan uji")


class AdminSmokeTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin", "admin@example.com", "pass"
        )

    def test_admin_index_groups_models_by_category_with_search(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:index"))

        self.assertContains(response, 'id="admin-menu-search"')
        for label in (
            "Profil Sekolah",
            "Beranda",
            "Program &amp; Akademik",
            "Berita &amp; Pengumuman",
            "Guru &amp; Staff",
            "Sarana &amp; Fasilitas",
        ):
            self.assertContains(response, label)

        for model in admin.site._registry:
            if model._meta.app_label != "otak_aplikasi":
                continue
            opts = model._meta
            changelist_url = reverse(
                f"admin:{opts.app_label}_{opts.model_name}_changelist"
            )
            self.assertContains(response, f'href="{changelist_url}"')

    def test_struktur_sekolah_admin_is_removed(self):
        self.client.force_login(self.superuser)

        self.assertNotIn(StrukturSekolah, admin.site._registry)
        self.assertEqual(
            self.client.get("/admin/otak_aplikasi/struktursekolah/").status_code,
            404,
        )
        self.assertNotContains(
            self.client.get(reverse("admin:index")),
            "/admin/otak_aplikasi/struktursekolah/",
        )

    def test_admin_dashboard_shows_stats_and_charts(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:index"))

        self.assertContains(response, "Berita per Kategori")
        self.assertContains(response, "Sebaran Guru per Jurusan")
        self.assertContains(response, "Komposisi Guru &amp; Staff")
        self.assertContains(response, "dashboard-stat-card")
        self.assertContains(response, "dashboard-bar-fill")
        self.assertContains(response, "Umum")
        self.assertContains(response, "RPL")
        self.assertContains(response, "Total 1 guru &amp; staff.")

    def test_all_otak_aplikasi_admin_pages_render(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

        for model in admin.site._registry:
            if model._meta.app_label != "otak_aplikasi":
                continue
            opts = model._meta
            with self.subTest(model=model.__name__):
                changelist_url = reverse(
                    f"admin:{opts.app_label}_{opts.model_name}_changelist"
                )
                add_url = reverse(f"admin:{opts.app_label}_{opts.model_name}_add")
                self.assertEqual(self.client.get(changelist_url).status_code, 200)
                self.assertEqual(self.client.get(add_url).status_code, 200)

                obj = model.objects.first()
                self.assertIsNotNone(obj, f"Data uji untuk {model.__name__} belum dibuat")
                change_url = reverse(
                    f"admin:{opts.app_label}_{opts.model_name}_change", args=[obj.pk]
                )
                self.assertEqual(self.client.get(change_url).status_code, 200)


class AdminConfigurationTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin-config", "admin-config@example.com", "pass"
        )

    def assertValidReference(self, model, model_admin, name, lookup=False):
        if name == "__str__":
            return
        base_name = name.split("__")[0] if lookup else name
        valid = hasattr(model_admin, base_name) or hasattr(model, base_name)
        self.assertTrue(
            valid,
            f"{model.__name__}Admin mereferensikan '{name}' yang tidak ada",
        )

    def test_admin_system_checks_pass(self):
        errors = [
            message
            for message in checks.run_checks()
            if message.level >= checks.ERROR
        ]
        self.assertEqual(errors, [])

    def test_admin_configuration_references_valid_fields(self):
        for model, model_admin in admin.site._registry.items():
            if model._meta.app_label != "otak_aplikasi":
                continue
            with self.subTest(model=model.__name__):
                for attr in (
                    "list_display",
                    "list_filter",
                    "search_fields",
                    "readonly_fields",
                    "list_editable",
                ):
                    for name in getattr(model_admin, attr, ()) or ():
                        self.assertValidReference(
                            model,
                            model_admin,
                            name,
                            lookup=attr in ("list_filter", "search_fields"),
                        )

                for fieldset_name, fieldset_options in getattr(
                    model_admin, "fieldsets", ()
                ) or ():
                    for field in fieldset_options.get("fields", ()):
                        self.assertValidReference(model, model_admin, field)

    def test_primary_admin_lists_are_customized(self):
        for model in (
            newsCategory,
            news,
            ektraCategory,
            ektra,
            Jurusan,
            categoryPengumuman,
            MataPelajaran,
            IdentitasSekolah,
        ):
            with self.subTest(model=model.__name__):
                self.assertNotEqual(
                    tuple(admin.site._registry[model].list_display), ("__str__",)
                )

    def test_jurusan_admin_annotates_guru_and_lab_counts(self):
        request = RequestFactory().get("/admin/")
        request.user = self.superuser
        queryset = admin.site._registry[Jurusan].get_queryset(request)

        self.assertIn("guru_total", queryset.query.annotations)
        self.assertIn("lab_total", queryset.query.annotations)

    def test_mitra_admin_exposes_website_field(self):
        request = RequestFactory().get("/admin/")
        request.user = self.superuser
        model_admin = admin.site._registry[MitraIndustri]
        inline = MitraIndustriInline(Jurusan, admin.site)

        self.assertIn("website", model_admin.list_display)
        self.assertIn("website", model_admin.search_fields)
        self.assertIn(
            "website",
            inline.get_formset(request).form.base_fields,
        )

    def test_pengumuman_admin_limits_staff_to_important(self):
        Pengumuman.objects.create(
            judul="Pengumuman Biasa",
            category=self.kategori_pengumuman,
            penting=False,
        )
        staff = User.objects.create_user(
            "staff-pengumuman", password="pass", is_staff=True
        )
        request = RequestFactory().get("/admin/")
        request.user = staff

        queryset = admin.site._registry[Pengumuman].get_queryset(request)

        self.assertEqual(list(queryset), [self.pengumuman])
