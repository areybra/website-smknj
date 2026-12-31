import json
from django import forms
from datetime import time, timedelta

from django.contrib import admin
from django.contrib.admin.widgets import AutocompleteSelect
from django.contrib.auth.models import User
from django.core import checks
from django.core.cache import cache
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from .admin import MitraIndustriInline
from .templatetags.admin_navigation import grouped_admin_menu
from .models import (
    AnggotaTimRedaksi,
    FasilitasLab,
    GaleriFoto,
    IdentitasSekolah,
    Jurusan,
    JadwalPelajaran,
    KataAlumni,
    Kelas,
    KontakSosial,
    Layanan,
    MataPelajaran,
    MitraIndustri,
    Pengumuman,
    RadjaChatLog,
    RadjaFaq,
    SchoolStatistics,
    StaffDanGuru,
    StrukturSekolah,
    TestimoniAlumni,
    TimRedaksi,
    TrainerMikroTik,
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
        cls.tim_redaksi = TimRedaksi.objects.create(
            nama="Redaksi Uji", deskripsi="Tim redaksi uji"
        )
        cls.anggota_redaksi = AnggotaTimRedaksi.objects.create(
            nama="Anggota Uji",
            job="Penulis",
            urutan=1,
        )
        cls.tim_redaksi.anggota.add(cls.anggota_redaksi)
        cls.tim_redaksi_lain = TimRedaksi.objects.create(nama="Redaksi Lain")
        cls.anggota_lain = AnggotaTimRedaksi.objects.create(
            nama="Anggota Lain",
            job="Editor",
            urutan=1,
        )
        cls.tim_redaksi_lain.anggota.add(cls.anggota_lain)
        cls.berita = news.objects.create(title="Berita Uji", category=cls.kategori_berita)
        cls.guru = StaffDanGuru.objects.create(
            nama="Guru Uji", jabatan="Guru", deskripsi="-", pendidikan="S1"
        )
        cls.kategori_ektra = ektraCategory.objects.create(name="Olahraga")
        cls.ekstrakurikuler = ektra.objects.create(
            title="Futsal",
            pembina="Guru Uji",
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
        cls.mata_pelajaran = MataPelajaran.objects.create(nama="Matematika")
        cls.guru.mata_pelajaran.add(cls.mata_pelajaran)
        cls.kelas = Kelas.objects.create(
            nama="X RPL 1", tingkat="X", jurusan=cls.jurusan
        )
        cls.jadwal = JadwalPelajaran.objects.create(
            kelas=cls.kelas,
            hari="Senin",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 0),
            mata_pelajaran=cls.mata_pelajaran,
            guru=cls.guru,
        )
        cls.lab = FasilitasLab.objects.create(
            jurusan=cls.jurusan, nama_lab="Lab RPL", deskripsi="Laboratorium uji"
        )
        cls.statistik = SchoolStatistics.objects.create()
        cls.layanan = Layanan.objects.create(nama="Layanan Uji")
        cls.identitas = IdentitasSekolah.objects.create(nama="SMK Nurul Jadid")
        cls.alumni = KataAlumni.objects.create(nama="Alumni Uji", pesan="Pesan uji")
        cls.faq = RadjaFaq.objects.create(
            question="Apa visi sekolah?",
            question_key="a" * 64,
            answer="Visi sekolah uji.",
            ask_count=3,
            is_cached=True,
        )
        cls.chat_log = RadjaChatLog.objects.create(
            question="Apa visi sekolah?",
            answer="Visi sekolah uji.",
        )
        cls.trainer = TrainerMikroTik.objects.create(
            nama="Trainer Uji", sertifikasi="MTCNA"
        )


class AdminSmokeTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin", "admin@example.com", "pass"
        )

    def test_admin_index_is_data_only_without_quick_menu(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:index"))

        self.assertNotContains(response, 'id="admin-menu-search"')
        self.assertNotContains(response, "Navigasi Cepat")
        self.assertNotContains(response, "Menu Pengelolaan")
        self.assertNotContains(response, "Recent actions")
        self.assertNotContains(response, "admin-group-card")
        self.assertContains(response, 'id="admin-dashboard-analytics"')
        self.assertContains(response, "dashboard-stat-card")

    def test_struktur_sekolah_admin_is_removed(self):
        self.client.force_login(self.superuser)

        self.assertNotIn(StrukturSekolah, admin.site._registry)
        self.assertEqual(
            self.client.get("/superlog/otak_aplikasi/struktursekolah/").status_code,
            404,
        )
        self.assertNotContains(
            self.client.get(reverse("admin:index")),
            "/superlog/otak_aplikasi/struktursekolah/",
        )

    def test_admin_menu_categories_cover_registered_models(self):
        request = RequestFactory().get("/superlog/")
        request.user = self.superuser
        grouped = grouped_admin_menu(admin.site.get_app_list(request))
        group_names = {group["label"]: [
            model["object_name"] for model in group["models"]
        ] for group in grouped}

        self.assertNotIn("Lainnya", group_names)
        self.assertEqual(
            group_names["Berita"],
            [
                "news",
                "newsCategory",
                "TimRedaksi",
                "AnggotaTimRedaksi",
            ],
        )
        self.assertEqual(
            group_names["Pengumuman"],
            ["Pengumuman", "categoryPengumuman"],
        )
        self.assertEqual(group_names["Chatbot"], ["RadjaFaq", "RadjaChatLog"])
        registered = {
            model.__name__ for model in admin.site._registry if model._meta.app_label == "otak_aplikasi"
        }
        displayed = {name for names in group_names.values() for name in names}
        self.assertEqual(displayed, registered)

    def test_kelas_change_form_filters_guru_by_mata_pelajaran(self):
        self.client.force_login(self.superuser)

        response = self.client.get(
            reverse("admin:otak_aplikasi_kelas_change", args=[self.kelas.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "js/admin-jadwal-guru.js")
        self.assertContains(
            response,
            f'data-mapel-ids="{self.mata_pelajaran.pk}"',
        )

    def test_admin_dashboard_shows_stats_and_charts(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:index"))

        self.assertContains(response, "Siswa per Jurusan")
        self.assertContains(response, "Berita per Kategori")
        self.assertContains(response, "Sebaran Guru per Jurusan")
        self.assertContains(response, "Komposisi Guru &amp; Staff")
        self.assertContains(response, "Peserta Ekstrakurikuler")
        self.assertContains(response, "dashboard-stat-card")
        self.assertContains(response, 'id="chart-students-per-jurusan"')
        self.assertContains(response, 'id="chart-news-by-category"')
        self.assertContains(response, 'id="chart-teachers-per-jurusan"')
        self.assertContains(response, 'id="chart-staff-composition"')
        self.assertContains(response, 'id="chart-extracurricular-participants"')

    def test_all_otak_aplikasi_admin_pages_render(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)
        request = RequestFactory().get("/")
        request.user = self.superuser

        for model in admin.site._registry:
            if model._meta.app_label != "otak_aplikasi":
                continue
            opts = model._meta
            model_admin = admin.site._registry[model]
            with self.subTest(model=model.__name__):
                changelist_url = reverse(
                    f"admin:{opts.app_label}_{opts.model_name}_changelist"
                )
                add_url = reverse(f"admin:{opts.app_label}_{opts.model_name}_add")
                self.assertEqual(self.client.get(changelist_url).status_code, 200)
                add_response = self.client.get(add_url)
                if model_admin.has_add_permission(request):
                    self.assertEqual(add_response.status_code, 200)
                else:
                    self.assertEqual(add_response.status_code, 403)

                obj = model.objects.first()
                self.assertIsNotNone(obj, f"Data uji untuk {model.__name__} belum dibuat")
                change_url = reverse(
                    f"admin:{opts.app_label}_{opts.model_name}_change", args=[obj.pk]
                )
                self.assertEqual(self.client.get(change_url).status_code, 200)

    def test_radja_research_log_is_read_only_in_admin(self):
        self.client.force_login(self.superuser)
        add_url = reverse("admin:otak_aplikasi_radjachatlog_add")
        change_url = reverse(
            "admin:otak_aplikasi_radjachatlog_change", args=[self.chat_log.pk]
        )

        self.assertEqual(self.client.get(add_url).status_code, 403)
        response = self.client.get(change_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Apa visi sekolah?")

    def test_dashboard_shows_top_radja_search_chart(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:index"))

        self.assertContains(response, "Pencarian AI Terpopuler (Top 5)")
        self.assertContains(response, 'id="chart-top-radja-searches"')

    def test_dashboard_api_returns_top_five_radja_searches(self):
        self.client.force_login(self.superuser)
        RadjaFaq.objects.filter(pk=self.faq.pk).update(ask_count=10, hit_count=5)
        for index in range(6):
            RadjaFaq.objects.create(
                question=f"Pertanyaan uji nomor {index}",
                question_key=f"{index:064d}",
                answer="Jawaban uji",
                ask_count=index + 1,
                hit_count=0,
            )

        response = self.client.get(reverse("admin_dashboard_api"))

        self.assertEqual(response.status_code, 200)
        items = response.json()["charts"]["top_radja_searches"]["items"]
        self.assertEqual(len(items), 5)
        self.assertEqual(items[0]["question"], "Apa visi sekolah?")
        self.assertEqual(items[0]["value"], 15)
        self.assertEqual(items[0]["ask_count"], 10)
        self.assertEqual(items[0]["hit_count"], 5)
        self.assertEqual(items[1]["value"], 6)
        self.assertEqual(
            [item["value"] for item in items],
            [15, 6, 5, 4, 3],
        )

    def test_redaksi_admin_pages_render_with_member_selection_and_logo_preview(self):
        TimRedaksi.objects.filter(pk=self.tim_redaksi.pk).update(
            logo="tim_redaksi/logos/logo.png"
        )
        self.client.force_login(self.superuser)

        for model_name, obj in (
            ("timredaksi", self.tim_redaksi),
            ("anggotatimredaksi", self.anggota_redaksi),
        ):
            with self.subTest(model=model_name):
                changelist = self.client.get(
                    reverse(f"admin:otak_aplikasi_{model_name}_changelist")
                )
                add = self.client.get(
                    reverse(f"admin:otak_aplikasi_{model_name}_add")
                )
                change = self.client.get(
                    reverse(
                        f"admin:otak_aplikasi_{model_name}_change", args=[obj.pk]
                    )
                )
                self.assertEqual(changelist.status_code, 200)
                self.assertEqual(add.status_code, 200)
                self.assertEqual(change.status_code, 200)

        change_url = reverse(
            "admin:otak_aplikasi_timredaksi_change", args=[self.tim_redaksi.pk]
        )
        response = self.client.get(change_url)

        self.assertContains(response, "js/admin-image-preview.js")
        self.assertContains(response, "data-admin-image-widget")
        self.assertContains(response, 'alt="Pratinjau gambar saat ini"')
        self.assertContains(response, 'name="anggota"')
        self.assertContains(response, "Anggota Uji - Penulis")
        self.assertNotContains(response, 'name="anggota-0-nama"')

        anggota_add = self.client.get(
            reverse("admin:otak_aplikasi_anggotatimredaksi_add")
        )
        self.assertContains(anggota_add, 'name="aktif"')
        self.assertContains(anggota_add, 'name="kontak"')
        self.assertContains(anggota_add, "Kontak yang dapat dihubungi")
        self.assertNotContains(anggota_add, 'name="tim"')

    def test_tim_redaksi_admin_selects_existing_member_without_creating_new(self):
        anggota_baru = AnggotaTimRedaksi.objects.create(
            nama="Anggota Baru", job="Fotografer"
        )
        self.client.force_login(self.superuser)
        change_url = reverse(
            "admin:otak_aplikasi_timredaksi_change", args=[self.tim_redaksi.pk]
        )

        response = self.client.post(
            change_url,
            {
                "nama": self.tim_redaksi.nama,
                "deskripsi": self.tim_redaksi.deskripsi,
                "anggota": [self.anggota_redaksi.pk, anggota_baru.pk],
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            set(self.tim_redaksi.anggota.values_list("pk", flat=True)),
            {self.anggota_redaksi.pk, anggota_baru.pk},
        )
        self.assertEqual(AnggotaTimRedaksi.objects.count(), 3)


class NewsRedaksiAdminTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin-news-redaksi", "admin-news-redaksi@example.com", "pass"
        )

    def setUp(self):
        self.client.force_login(self.superuser)

    def _news_payload(self, **overrides):
        data = {
            "title": "Berita Redaksi Baru",
            "slug": "",
            "category": self.kategori_berita.pk,
            "content": "",
            "tim_redaksi": self.tim_redaksi.pk,
        }
        data.update(overrides)
        return data

    def test_news_admin_form_only_selects_tim_redaksi(self):
        response = self.client.get(reverse("admin:otak_aplikasi_news_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="tim_redaksi"')
        self.assertNotContains(response, 'name="anggota_tim"')

    def test_news_admin_saves_selected_team(self):
        response = self.client.post(
            reverse("admin:otak_aplikasi_news_add"), self._news_payload()
        )

        self.assertEqual(response.status_code, 302)
        berita = news.objects.get(title="Berita Redaksi Baru")
        self.assertEqual(berita.tim_redaksi, self.tim_redaksi)

    def test_news_admin_allows_changing_existing_team(self):
        berita = news.objects.create(
            title="Berita Lama",
            category=self.kategori_berita,
            tim_redaksi=self.tim_redaksi,
        )
        payload = self._news_payload(
            title=berita.title,
            slug=berita.slug,
            tim_redaksi=self.tim_redaksi_lain.pk,
        )

        response = self.client.post(
            reverse("admin:otak_aplikasi_news_change", args=[berita.pk]), payload
        )

        self.assertEqual(response.status_code, 302)
        berita.refresh_from_db()
        self.assertEqual(berita.tim_redaksi, self.tim_redaksi_lain)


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

    def test_jurusan_admin_uses_kaprodi_autocomplete(self):
        self.client.force_login(self.superuser)
        model_admin = admin.site._registry[Jurusan]
        self.assertIn("kaprodi", model_admin.autocomplete_fields)
        self.assertIn("kaprodi", model_admin.list_select_related)
        self.assertNotIn("kaprodi_nama", model_admin.search_fields)
        self.assertIn("kaprodi__nama", model_admin.search_fields)

        response = self.client.get(reverse("admin:otak_aplikasi_jurusan_add"))

        self.assertContains(response, 'name="kaprodi"')
        self.assertNotContains(response, 'name="kaprodi_nama"')
        self.assertNotContains(response, 'name="kaprodi_email"')
        self.assertNotContains(response, 'name="kaprodi_foto"')

    def test_staff_admin_has_email_field(self):
        self.client.force_login(self.superuser)

        response = self.client.get(
            reverse("admin:otak_aplikasi_staffdanguru_change", args=[self.guru.pk])
        )

        self.assertContains(response, 'name="email"')
        self.assertIn("email", admin.site._registry[StaffDanGuru].search_fields)

    def test_ektra_admin_pembina_is_text_field(self):
        self.client.force_login(self.superuser)
        model_admin = admin.site._registry[ektra]
        self.assertNotIn("pembina", model_admin.autocomplete_fields)
        self.assertNotIn("pembina", model_admin.list_select_related)
        self.assertIn("pembina", model_admin.search_fields)
        self.assertIn("pembina", model_admin.list_display)

        response = self.client.get(reverse("admin:otak_aplikasi_ektra_add"))

        self.assertContains(response, 'name="pembina"')
        field = response.context["adminform"].form.fields["pembina"]
        self.assertIsInstance(field, forms.CharField)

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
        request = RequestFactory().get("/superlog/")
        request.user = self.superuser
        queryset = admin.site._registry[Jurusan].get_queryset(request)

        self.assertIn("guru_total", queryset.query.annotations)
        self.assertIn("lab_total", queryset.query.annotations)

    def test_mitra_admin_exposes_website_field(self):
        request = RequestFactory().get("/superlog/")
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
        request = RequestFactory().get("/superlog/")
        request.user = staff

        queryset = admin.site._registry[Pengumuman].get_queryset(request)

        self.assertEqual(list(queryset), [self.pengumuman])


class KontakSosialAdminTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin-kontak", "admin-kontak@example.com", "pass"
        )

    def setUp(self):
        self.client.force_login(self.superuser)

    def test_form_menolak_mailto_dan_tel_tanpa_menyimpan(self):
        add_url = reverse("admin:otak_aplikasi_kontaksosial_add")
        for bad_url in ("mailto:a@example.com", "TEL:+6281"):
            with self.subTest(url=bad_url):
                jumlah_awal = KontakSosial.objects.count()
                response = self.client.post(
                    add_url,
                    {
                        "nama": "Kontak Ditolak",
                        "ikon": "link",
                        "url": bad_url,
                        "posisi": "atas",
                        "aktif": "on",
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "IdentitasSekolah")
                self.assertEqual(KontakSosial.objects.count(), jumlah_awal)

        obj = KontakSosial.objects.create(
            nama="Kontak Perubahan",
            ikon="link",
            url="https://example.com/awal",
            posisi="atas",
        )
        change_url = reverse(
            "admin:otak_aplikasi_kontaksosial_change", args=[obj.pk]
        )
        response = self.client.post(
            change_url,
            {
                "nama": obj.nama,
                "ikon": obj.ikon,
                "url": "mailto:tujuan@example.com",
                "posisi": obj.posisi,
                "aktif": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        obj.refresh_from_db()
        self.assertEqual(obj.url, "https://example.com/awal")

    def test_form_menerima_url_media_sosial_dan_empat_posisi(self):
        add_url = reverse("admin:otak_aplikasi_kontaksosial_add")
        posisi_list = ["atas", "kanan_atas", "kanan_bawah", "bawah"]
        for posisi in posisi_list:
            with self.subTest(posisi=posisi):
                nama = f"Kanal {posisi}"
                response = self.client.post(
                    add_url,
                    {
                        "nama": nama,
                        "ikon": "public",
                        "url": f"https://example.com/{posisi}",
                        "posisi": posisi,
                        "aktif": "on",
                    },
                )
                self.assertEqual(response.status_code, 302)
                self.assertTrue(
                    KontakSosial.objects.filter(nama=nama, posisi=posisi).exists()
                )

    def test_pilihan_posisi_form_hanya_empat(self):
        response = self.client.get(reverse("admin:otak_aplikasi_kontaksosial_add"))
        choices = response.context["adminform"].form.fields["posisi"].choices
        values = [value for value, _ in choices]

        self.assertEqual(
            values, ["atas", "kanan_atas", "kanan_bawah", "bawah"]
        )


class AdminImagePreviewTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin-preview", "admin-preview@example.com", "pass"
        )
        cls.berita.image = "news/images/uji.jpg"
        cls.berita.save()
        cls.ekstrakurikuler.image = "ektra/images/uji.jpg"
        cls.ekstrakurikuler.save()
        cls.mitra.logo = "jurusan/mitra/logo.png"
        cls.mitra.save()
        cls.jurusan.logo = "jurusan/logos/logo.png"
        cls.jurusan.save()
        cls.guru.image = "staff_dan_guru/guru.jpg"
        cls.guru.save()
        cls.lab.gambar = "fasilitas_lab/images/lab.jpg"
        cls.lab.save()
        cls.alumni.foto = "alumni/alumni.jpg"
        cls.alumni.save()
        cls.talent_jurusan = GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.CUTOUT,
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.HERO,
            jurusan=cls.jurusan,
            foto="galeri/talent-jurusan.png",
        )
        cls.testimoni = TestimoniAlumni.objects.create(
            jurusan=cls.jurusan,
            nama="Alumni Uji",
            jabatan="Developer",
            perusahaan="PT Uji",
            tahun_lulus=2024,
            testimoni="Testimoni uji",
            image="jurusan/testimoni/alumni.jpg",
        )

    def setUp(self):
        self.client.force_login(self.superuser)

    def test_changelist_displays_clickable_thumbnails(self):
        cases = (
            ("news", self.berita.image.url, ""),
            ("ektra", self.ekstrakurikuler.image.url, ""),
            ("mitraindustri", self.mitra.logo.url, "admin-thumb--contain"),
            ("jurusan", self.jurusan.logo.url, "admin-thumb--contain"),
            ("fotokegiatan", self.galeri.foto.url, ""),
            ("fototalent", self.talent_jurusan.foto.url, "admin-thumb--contain"),
            ("staffdanguru", self.guru.image.url, ""),
            ("fasilitaslab", self.lab.gambar.url, ""),
            ("kataalumni", self.alumni.foto.url, ""),
        )

        for model_name, image_url, extra_class in cases:
            with self.subTest(model=model_name):
                response = self.client.get(
                    reverse(f"admin:otak_aplikasi_{model_name}_changelist")
                )

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, f'src="{image_url}"')
                self.assertContains(response, f'href="{image_url}"')
                self.assertContains(response, 'class="admin-thumb-link"')
                if extra_class:
                    self.assertContains(response, extra_class)

    def test_changelist_without_image_uses_placeholder(self):
        news.objects.create(
            title="Berita Tanpa Gambar", category=self.kategori_berita
        )

        response = self.client.get(
            reverse("admin:otak_aplikasi_news_changelist")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "admin-thumb--empty")
        self.assertContains(response, "Berita Tanpa Gambar")

    def test_change_form_previews_existing_images(self):
        response = self.client.get(
            reverse("admin:otak_aplikasi_jurusan_change", args=[self.jurusan.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-admin-image-widget")
        self.assertContains(response, "js/admin-image-preview.js")
        self.assertContains(response, 'alt="Pratinjau gambar saat ini"')
        for image_url in (
            self.jurusan.logo.url,
            self.mitra.logo.url,
            self.galeri.foto.url,
            self.talent_jurusan.foto.url,
            self.testimoni.image.url,
        ):
            with self.subTest(image_url=image_url):
                self.assertContains(response, f'src="{image_url}"')

    def test_add_form_uses_preview_widget_without_initial_image(self):
        response = self.client.get(reverse("admin:otak_aplikasi_news_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-admin-image-widget")
        self.assertContains(response, "js/admin-image-preview.js")
        self.assertNotContains(response, 'alt="Pratinjau gambar saat ini"')



class AdminRealtimeChartsTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin-charts", "admin-charts@example.com", "pass"
        )
        cls.guru.jurusan.add(cls.jurusan)

    def setUp(self):
        self.client.force_login(self.superuser)

    def test_dashboard_exposes_realtime_chart_assets_and_containers(self):
        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "vendor/echarts/echarts.min.js")
        self.assertContains(response, "js/admin-dashboard-charts.js")
        self.assertContains(response, 'id="admin-dashboard-analytics"')
        self.assertContains(response, 'data-dashboard-api="/superlog/dashboard-data/"')
        self.assertContains(response, 'id="admin-dashboard-initial-data"')
        self.assertContains(response, 'id="admin-dashboard-refresh"')
        self.assertContains(response, "Tren Berita per Bulan")
        self.assertContains(response, "Komposisi Konten")
        self.assertContains(response, "Pertumbuhan Total Konten")
        self.assertContains(response, "Kontribusi Jenis Konten")
        self.assertContains(response, "Alur Jurusan ke Guru, Lab, Mitra, Galeri")
        self.assertContains(response, "Siswa per Jurusan")
        self.assertContains(response, "Komposisi Guru &amp; Staff")
        self.assertContains(response, "Berita per Kategori")
        self.assertContains(response, "Sebaran Guru per Jurusan")
        self.assertContains(response, "Peserta Ekstrakurikuler")
        for chart_id in (
            "chart-students-per-jurusan",
            "chart-teachers-per-jurusan",
            "chart-staff-composition",
            "chart-news-by-category",
            "chart-extracurricular-participants",
            "chart-news-trend",
            "chart-content-composition",
            "chart-content-growth",
            "chart-content-contribution",
            "chart-top-radja-searches",
            "chart-jurusan-flow",
        ):
            with self.subTest(chart_id=chart_id):
                self.assertContains(response, f'id="{chart_id}"')

    def test_dashboard_api_requires_staff_account(self):
        self.client.logout()
        anonymous = self.client.get(reverse("admin_dashboard_api"))
        self.assertEqual(anonymous.status_code, 403)

        regular_user = User.objects.create_user(
            "bukan-staff", password="pass", is_staff=False
        )
        self.client.force_login(regular_user)
        forbidden = self.client.get(reverse("admin_dashboard_api"))
        self.assertEqual(forbidden.status_code, 403)

        staff_user = User.objects.create_user(
            "staff-charts", password="pass", is_staff=True
        )
        self.client.force_login(staff_user)
        allowed = self.client.get(reverse("admin_dashboard_api"))
        self.assertEqual(allowed.status_code, 200)

    def test_dashboard_api_rejects_non_get_methods(self):
        response = self.client.post(reverse("admin_dashboard_api"))
        self.assertEqual(response.status_code, 405)

    def test_dashboard_api_returns_chart_datasets(self):
        now = timezone.localtime()
        previous_month = (now.replace(day=1) - timedelta(days=1)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        news.objects.filter(pk=self.berita.pk).update(created_at=previous_month)
        Jurusan.objects.filter(pk=self.jurusan.pk).update(jumlah_siswa=120, kuota=40)
        ektra.objects.filter(pk=self.ekstrakurikuler.pk).update(
            siswa_aktif=25, prestasi=2
        )
        ektra.objects.create(
            title="Tari",
            pembina="Guru Uji",
            lokasi="Aula",
            jadwal="15.00 - 17.00",
            hari="Sabtu",
            type_ektra="Pilihan",
            siswa_aktif=10,
            prestasi=1,
            tahun=2026,
            category=self.kategori_ektra,
        )

        response = self.client.get(reverse("admin_dashboard_api"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        payload = response.json()
        self.assertIn("generated_at", payload)
        charts = payload["charts"]
        self.assertEqual(
            charts["students_per_jurusan"]["items"],
            [{"name": "RPL", "value": 120, "kuota": 40}],
        )
        self.assertEqual(
            charts["news_by_category"]["items"],
            [{"name": "Umum", "value": 1}],
        )
        self.assertEqual(
            charts["teachers_per_jurusan"]["items"],
            [{"name": "RPL", "value": 1}],
        )
        self.assertEqual(charts["staff_composition"]["total"], 1)
        self.assertEqual(
            {
                item["name"]: item["value"]
                for item in charts["staff_composition"]["items"]
            },
            {"Produktif": 0, "Umum": 1},
        )
        self.assertEqual(
            charts["extracurricular_participants"]["items"],
            [
                {
                    "name": "Futsal",
                    "value": 25,
                    "prestasi": 2,
                    "type_ektra": "Wajib",
                },
                {
                    "name": "Tari",
                    "value": 10,
                    "prestasi": 1,
                    "type_ektra": "Pilihan",
                },
            ],
        )
        self.assertEqual(len(charts["news_trend"]["labels"]), 12)
        self.assertEqual(charts["news_trend"]["values"][-2], 1)
        self.assertEqual(charts["news_trend"]["values"][-1], 0)

        composition = {
            item["name"]: item["value"]
            for item in charts["content_composition"]
        }
        self.assertEqual(
            composition,
            {
                "Berita": 1,
                "Pengumuman": 1,
                "Ekstrakurikuler": 2,
                "Galeri Foto": 2,
            },
        )
        self.assertEqual(charts["content_growth"]["values"][-1], 6)
        self.assertEqual(charts["content_contribution"]["total"], 6)
        self.assertEqual(charts["content_contribution"]["values"], [1, 1, 2, 2])

        flow = charts["jurusan_flow"]
        self.assertIn({"name": "Jurusan: RPL"}, flow["nodes"])
        self.assertIn(
            {
                "source": "Jurusan: RPL",
                "target": "Guru & Staff",
                "value": 1,
            },
            flow["links"],
        )
        for target in ("Laboratorium", "Mitra Industri", "Galeri Foto"):
            with self.subTest(target=target):
                self.assertIn(
                    {
                        "source": "Jurusan: RPL",
                        "target": target,
                        "value": 1,
                    },
                    flow["links"],
                )

    def test_dashboard_api_reflects_new_data_without_cache(self):
        first = self.client.get(reverse("admin_dashboard_api")).json()
        first_news = {
            item["name"]: item["value"]
            for item in first["charts"]["content_composition"]
        }["Berita"]
        first_students = first["charts"]["students_per_jurusan"]["items"][0]["value"]

        news.objects.create(title="Berita Baru", category=self.kategori_berita)
        Jurusan.objects.filter(pk=self.jurusan.pk).update(
            jumlah_siswa=first_students + 15
        )

        second = self.client.get(reverse("admin_dashboard_api")).json()
        second_news = {
            item["name"]: item["value"]
            for item in second["charts"]["content_composition"]
        }["Berita"]
        self.assertEqual(second_news, first_news + 1)
        self.assertEqual(
            second["charts"]["students_per_jurusan"]["items"][0]["value"],
            first_students + 15,
        )


class AdminEmptyChartsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            "admin-empty-charts", "admin-empty-charts@example.com", "pass"
        )

    def test_dashboard_api_handles_empty_database(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin_dashboard_api"))

        self.assertEqual(response.status_code, 200)
        charts = response.json()["charts"]
        self.assertEqual(len(charts["news_trend"]["labels"]), 12)
        self.assertEqual(charts["news_trend"]["values"], [0] * 12)
        self.assertEqual(charts["content_growth"]["values"], [0] * 12)
        self.assertEqual(charts["content_contribution"]["total"], 0)
        self.assertEqual(charts["jurusan_flow"], {"nodes": [], "links": []})
        self.assertEqual(charts["top_radja_searches"], {"items": []})
        self.assertEqual(charts["students_per_jurusan"], {"items": []})
        self.assertEqual(charts["teachers_per_jurusan"], {"items": []})
        self.assertEqual(charts["news_by_category"], {"items": []})
        self.assertEqual(charts["extracurricular_participants"], {"items": []})
        self.assertEqual(charts["staff_composition"]["total"], 0)
        self.assertEqual(
            [item["value"] for item in charts["staff_composition"]["items"]],
            [0, 0],
        )

    def test_dashboard_page_renders_with_empty_database(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="admin-dashboard-analytics"')
        self.assertContains(response, 'id="chart-students-per-jurusan"')


class SortableAdminTests(AdminTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.create_minimal_data()
        cls.superuser = User.objects.create_superuser(
            "admin-sortable", "admin-sortable@example.com", "pass"
        )
        cls.layanan.delete()
        cls.anggota_redaksi.delete()
        cls.anggota_lain.delete()
        cls.layanan_a = Layanan.objects.create(nama="Layanan A", urutan=0)
        cls.layanan_b = Layanan.objects.create(nama="Layanan B", urutan=1)
        cls.layanan_c = Layanan.objects.create(nama="Layanan C", urutan=2)
        cls.anggota_a = AnggotaTimRedaksi.objects.create(
            nama="Anggota A", job="Penulis", urutan=0
        )
        cls.anggota_b = AnggotaTimRedaksi.objects.create(
            nama="Anggota B", job="Editor", urutan=1
        )
        cls.anggota_c = AnggotaTimRedaksi.objects.create(
            nama="Anggota C", job="Fotografer", urutan=2
        )

    def setUp(self):
        self.client.force_login(self.superuser)

    def _restore_layanan_order(self):
        Layanan.objects.filter(pk=self.layanan_a.pk).update(urutan=0)
        Layanan.objects.filter(pk=self.layanan_b.pk).update(urutan=1)
        Layanan.objects.filter(pk=self.layanan_c.pk).update(urutan=2)

    def _assert_layanan_old_order(self):
        self.assertEqual(
            list(
                Layanan.objects.filter(
                    pk__in=[self.layanan_a.pk, self.layanan_b.pk, self.layanan_c.pk]
                ).order_by("urutan", "id")
            ),
            [self.layanan_a, self.layanan_b, self.layanan_c],
        )

    def test_changelist_uses_sortable_template_and_disables_drag_on_query(self):
        url = reverse("admin:otak_aplikasi_layanan_changelist")
        response = self.client.get(url)
        self.assertTemplateUsed(response, "admin/sortable_change_list.html")
        self.assertContains(response, "data-sortable-reorder")
        self.assertContains(response, 'data-sortable-enabled="true"')
        self.assertContains(response, "js/admin-drag-reorder.js")
        filtered = self.client.get(url, {"q": "Layanan"})
        self.assertContains(filtered, 'data-sortable-enabled="false"')

    def test_admin_forms_and_lists_hide_urutan(self):
        layanan_admin = admin.site._registry[Layanan]
        anggota_admin = admin.site._registry[AnggotaTimRedaksi]
        self.assertNotIn("urutan", layanan_admin.list_display)
        self.assertNotIn("urutan", layanan_admin.list_editable)
        self.assertNotIn("urutan", anggota_admin.list_display)
        for model_name in ("layanan", "anggotatimredaksi"):
            with self.subTest(model=model_name):
                changelist = self.client.get(
                    reverse(f"admin:otak_aplikasi_{model_name}_changelist")
                )
                self.assertNotContains(changelist, 'name="urutan"')
        for url in (
            reverse("admin:otak_aplikasi_layanan_add"),
            reverse("admin:otak_aplikasi_layanan_change", args=[self.layanan_a.pk]),
            reverse("admin:otak_aplikasi_anggotatimredaksi_add"),
            reverse(
                "admin:otak_aplikasi_anggotatimredaksi_change",
                args=[self.anggota_a.pk],
            ),
        ):
            with self.subTest(url=url):
                self.assertNotContains(self.client.get(url), 'name="urutan"')

    def test_reorder_layanan_updates_order_and_clears_cache(self):
        cache.set("sortable_probe", "x")
        ids = [self.layanan_c.pk, self.layanan_b.pk, self.layanan_a.pk]
        response = self.client.post(
            reverse("admin:otak_aplikasi_layanan_reorder"),
            data=json.dumps({"ids": ids}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})
        self.assertEqual(
            list(Layanan.objects.filter(pk__in=ids).order_by("urutan", "id")),
            [self.layanan_c, self.layanan_b, self.layanan_a],
        )
        self.assertIsNone(cache.get("sortable_probe"))

    def test_reorder_anggota_updates_urutan_range(self):
        ids = [self.anggota_c.pk, self.anggota_b.pk, self.anggota_a.pk]
        response = self.client.post(
            reverse("admin:otak_aplikasi_anggotatimredaksi_reorder"),
            data=json.dumps({"ids": ids}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})
        urutan_by_id = dict(
            AnggotaTimRedaksi.objects.filter(pk__in=ids).values_list("pk", "urutan")
        )
        self.assertEqual(
            urutan_by_id,
            {
                self.anggota_c.pk: 0,
                self.anggota_b.pk: 1,
                self.anggota_a.pk: 2,
            },
        )
        self.assertEqual(
            list(
                AnggotaTimRedaksi.objects.filter(pk__in=ids).order_by("urutan", "id")
            ),
            [self.anggota_c, self.anggota_b, self.anggota_a],
        )

    def test_reorder_rejects_invalid_payloads_without_changing_order(self):
        url = reverse("admin:otak_aplikasi_layanan_reorder")
        foreign_id = (
            Layanan.objects.order_by("-pk").values_list("pk", flat=True).first() + 1000
        )
        invalid_payloads = (
            ("partial", {"ids": [self.layanan_a.pk]}),
            (
                "duplicate",
                {"ids": [self.layanan_a.pk, self.layanan_a.pk, self.layanan_c.pk]},
            ),
            (
                "foreign",
                {"ids": [self.layanan_a.pk, self.layanan_b.pk, foreign_id]},
            ),
            (
                "non_integer",
                {"ids": [self.layanan_a.pk, self.layanan_b.pk, "bukan-id"]},
            ),
            ("boolean", {"ids": [self.layanan_a.pk, self.layanan_b.pk, True]}),
            ("missing_ids", {}),
            ("wrong_type", {"ids": "semua"}),
        )
        for name, payload in invalid_payloads:
            with self.subTest(name=name):
                self._restore_layanan_order()
                response = self.client.post(
                    url,
                    data=json.dumps(payload),
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 400)
                self._assert_layanan_old_order()

        self._restore_layanan_order()
        malformed = self.client.post(
            url, data="{bukan json", content_type="application/json"
        )
        self.assertEqual(malformed.status_code, 400)
        self._assert_layanan_old_order()

    def test_reorder_rejects_stale_list_when_data_changes(self):
        Layanan.objects.create(nama="Layanan Baru", urutan=3)
        payload = {
            "ids": [self.layanan_c.pk, self.layanan_b.pk, self.layanan_a.pk]
        }
        response = self.client.post(
            reverse("admin:otak_aplikasi_layanan_reorder"),
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self._assert_layanan_old_order()

    def test_reorder_rejects_non_post_method(self):
        response = self.client.get(reverse("admin:otak_aplikasi_layanan_reorder"))

        self.assertEqual(response.status_code, 405)

    def test_reorder_requires_change_permission(self):
        staff = User.objects.create_user(
            "staff-tanpa-izin", password="pass", is_staff=True
        )
        self.client.force_login(staff)
        payload = {
            "ids": [self.layanan_c.pk, self.layanan_b.pk, self.layanan_a.pk]
        }

        response = self.client.post(
            reverse("admin:otak_aplikasi_layanan_reorder"),
            data=json.dumps(payload),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self._assert_layanan_old_order()

    def test_reorder_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.superuser)
        url = reverse("admin:otak_aplikasi_layanan_reorder")
        payload = {
            "ids": [self.layanan_c.pk, self.layanan_b.pk, self.layanan_a.pk]
        }

        without_token = client.post(
            url,
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(without_token.status_code, 403)
        self._assert_layanan_old_order()

        changelist = client.get(reverse("admin:otak_aplikasi_layanan_changelist"))
        csrf_token = changelist.cookies["csrftoken"].value
        with_token = client.post(
            url,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(with_token.status_code, 200)
        self.assertEqual(with_token.json(), {"ok": True})
        self.assertEqual(
            list(
                Layanan.objects.filter(pk__in=payload["ids"]).order_by("urutan", "id")
            ),
            [self.layanan_c, self.layanan_b, self.layanan_a],
        )
