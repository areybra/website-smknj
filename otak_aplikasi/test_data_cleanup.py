from django.apps import apps
from django.contrib import admin
from django.core.cache import cache
from django.core.exceptions import FieldDoesNotExist
from django.template import Context, Template
from django.test import Client, TestCase
from django.urls import reverse

from .models import (
    FasilitasLab,
    Jurusan,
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


class ExcerptFilterTests(TestCase):
    def render(self, payload, words=20):
        template = Template(
            "{% load rich_text %}{{ value|excerpt:" + str(words) + " }}"
        )
        return template.render(Context({"value": payload}))

    def test_strips_markup_and_collapses_whitespace(self):
        output = self.render(
            "<p>Halo&nbsp;<strong>dunia</strong>\n\n  baru</p>"
        )
        self.assertEqual(output, "Halo dunia baru")

    def test_unescapes_entities_once_without_double_escaping(self):
        output = self.render("<p>Tom &amp; Jerry &lt;3</p>")
        self.assertEqual(output, "Tom &amp; Jerry &lt;3")

    def test_truncates_by_words_with_ellipsis(self):
        output = self.render("<p>satu dua tiga empat</p>", 2)
        self.assertEqual(output, "satu dua…")

    def test_empty_values(self):
        self.assertEqual(self.render(""), "")
        self.assertEqual(self.render(None), "")

    def test_script_markup_is_removed(self):
        output = self.render("<p>aman</p><script>alert(1)</script>")
        self.assertNotIn("<script", output)


class DerivedCounterTests(TestCase):
    def test_jurusan_guru_count_uses_linked_guru(self):
        jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        guru = StaffDanGuru.objects.create(
            nama="Guru A", jabatan="Guru", deskripsi="-", pendidikan="S1"
        )
        self.assertEqual(jurusan.guru_count, 0)

        guru.jurusan.add(jurusan)

        self.assertEqual(jurusan.guru_count, 1)

    def test_jurusan_lab_count_uses_laboratorium(self):
        jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        self.assertEqual(jurusan.lab_count, 0)

        FasilitasLab.objects.create(jurusan=jurusan, nama_lab="Lab 1", deskripsi="uji")

        self.assertEqual(jurusan.lab_count, 1)

    def test_school_statistics_total_instruktur_counts_distinct_teachers(self):
        jurusan_a = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        jurusan_b = Jurusan.objects.create(nama="TKJ", kode_jurusan="TKJ")
        guru = StaffDanGuru.objects.create(
            nama="Guru", jabatan="Guru", deskripsi="-", pendidikan="S1"
        )
        guru.jurusan.add(jurusan_a, jurusan_b)
        StaffDanGuru.objects.create(
            nama="Kepala", jabatan="Kepala Sekolah", deskripsi="-", pendidikan="S1"
        )
        stats = SchoolStatistics.objects.create()

        self.assertEqual(stats.total_instruktur, 1)


class DeadDataRemovedTests(TestCase):
    def assertFieldRemoved(self, model, field_name):
        with self.assertRaises(FieldDoesNotExist):
            model._meta.get_field(field_name)

    def test_dead_fields_removed(self):
        for model, field_name in (
            (Jurusan, "deskripsi_singkat"),
            (Jurusan, "tujuan"),
            (Jurusan, "view_count"),
            (Jurusan, "guru_count"),
            (Jurusan, "lab_count"),
            (news, "video"),
            (newsCategory, "description"),
            (ektraCategory, "description"),
        ):
            with self.subTest(model=model.__name__, field=field_name):
                self.assertFieldRemoved(model, field_name)

    def test_profil_sekolah_model_and_admin_removed(self):
        self.assertNotIn("profilsekolah", apps.all_models["otak_aplikasi"])
        self.assertNotIn(
            "ProfilSekolah",
            [model.__name__ for model in admin.site._registry],
        )

    def test_visi_misi_model_and_admin_removed(self):
        self.assertNotIn("visimisi", apps.all_models["otak_aplikasi"])
        self.assertNotIn(
            "VisiMisi",
            [model.__name__ for model in admin.site._registry],
        )


class StrukturGuruFallbackTests(TestCase):
    def make_guru(self, nama, jabatan):
        return StaffDanGuru.objects.create(
            nama=nama, jabatan=jabatan, deskripsi="-", pendidikan="S1"
        )

    def test_linked_guru_overrides_stale_node_copy(self):
        guru = self.make_guru(
            "Nama Guru Baru", "Wakil Kepala Sekolah Bidang Kurikulum"
        )
        node = StrukturSekolah.objects.create(
            nama="Nama Lama", jabatan="Jabatan Lama", guru=guru
        )

        self.assertEqual(node.nama_tampil, "Nama Guru Baru")
        self.assertEqual(node.jabatan_tampil, "Wakil Kepala Sekolah Bidang Kurikulum")

    def test_node_without_guru_uses_own_fields(self):
        node = StrukturSekolah.objects.create(
            nama="Nama Lokal", jabatan="Jabatan Lokal"
        )

        self.assertEqual(node.nama_tampil, "Nama Lokal")
        self.assertEqual(node.jabatan_tampil, "Jabatan Lokal")

    def test_page_uses_guru_identity_and_position(self):
        cache.clear()
        client = Client(HTTP_HOST="localhost")
        root = StrukturSekolah.objects.create(
            nama="Kepala Lama",
            jabatan="Jabatan Lama",
            guru=self.make_guru("Kepala Baru", "Kepala Sekolah"),
        )
        waka = StrukturSekolah.objects.create(
            nama="Waka Lama",
            jabatan="Jabatan Lama",
            induk=root,
            guru=self.make_guru(
                "Waka Baru", "Wakil Kepala Sekolah Bidang Akademik"
            ),
        )

        response = client.get(reverse("struktur_sekolah"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["waka_nodes"], [waka])
        self.assertContains(response, "Kepala Baru")
        self.assertContains(response, "Waka Baru")
        self.assertNotContains(response, "Kepala Lama")
        self.assertNotContains(response, "Waka Lama")


class GlobalSearchTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")

    def test_berita_snippet_is_plain_text_with_single_escaping(self):
        category = newsCategory.objects.create(name="Umum")
        news.objects.create(
            title="Berita Uji Ampersand",
            content="<p>Tom &amp; Jerry " + "isi " * 80 + "</p>",
            category=category,
        )

        response = self.client.get(reverse("global_search"), {"q": "Ampersand"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tom &amp; Jerry")
        self.assertNotContains(response, "Tom &amp;amp; Jerry")

    def test_jurusan_search_uses_deskripsi_lengkap(self):
        Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            deskripsi_lengkap="<p>Belajar pemrograman aplikasi.</p>",
        )

        response = self.client.get(reverse("global_search"), {"q": "pemrograman"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rekayasa Perangkat Lunak")
        self.assertContains(response, "Belajar pemrograman aplikasi.")

    def test_pengumuman_snippet_strips_html(self):
        category = categoryPengumuman.objects.create(nama="Umum")
        Pengumuman.objects.create(
            judul="Pengumuman Uji Snippet",
            deskripsi="<p>Isi <strong>pengumuman</strong> penting.</p>",
            category=category,
        )

        response = self.client.get(reverse("global_search"), {"q": "Snippet"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Isi pengumuman penting.")
        self.assertNotContains(response, "&lt;p&gt;")


class EktraTemplateTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")

    def test_detail_uses_direct_video_url_and_list_shows_siswa_aktif(self):
        category = ektraCategory.objects.create(name="Olahraga")
        pembina = StaffDanGuru.objects.create(
            nama="Dimas",
            jabatan="Guru Mata Pelajaran",
            deskripsi="",
            pendidikan="S1",
        )
        obj = ektra.objects.create(
            title="Futsal",
            slug="futsal",
            pembina=pembina,
            lokasi="Lapangan",
            content="<p>Latihan rutin futsal.</p>",
            jadwal="15.00 - 17.00",
            hari="Jumat",
            type_ektra="Wajib",
            siswa_aktif=34,
            prestasi=7,
            tahun=2026,
            video="https://example.com/video.mp4",
            category=category,
        )

        detail = self.client.get(
            reverse("extracurricular_detail", args=[obj.slug])
        )
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'src="https://example.com/video.mp4"')

        listing = self.client.get(reverse("extracurricular"))
        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, "Siswa aktif: 34")
        self.assertNotContains(listing, "Kuota:")
