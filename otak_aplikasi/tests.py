import os
import shutil
import tempfile
import uuid
import warnings

import io

from PIL import Image

from django.contrib.auth.models import User
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.template import Context, Template
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.paginator import UnorderedObjectListWarning
from django.http import Http404
from django.test import Client, RequestFactory, TestCase, override_settings

from .models import (
    FasilitasLab,
    FilePengumuman,
    GaleriFoto,
    Jurusan,
    KontakSosial,
    Pengumuman,
    StaffDanGuru,
    StrukturSekolah,
    categoryPengumuman,
)
from .utils import compress_image
from .admin import GaleriFotoInline
from .management.commands.seed_dummy import seed_galeri

TEMP_MEDIA = tempfile.mkdtemp(prefix="smknj_test_media_")


def png_bytes(pad_to=0):
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (120, 30, 200)).save(buffer, format="PNG")
    data = buffer.getvalue()
    if pad_to > len(data):
        data += b"\x00" * (pad_to - len(data))
    return data


def rgba_png_bytes():
    buffer = io.BytesIO()
    Image.new("RGBA", (8, 8), (120, 30, 200, 0)).save(buffer, format="PNG")
    return buffer.getvalue()


@override_settings(MEDIA_ROOT=TEMP_MEDIA, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class BaseTest(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()

    def make_attachment(self, name="a.txt", content=b"hello"):
        category = categoryPengumuman.objects.create(nama="Umum")
        announcement = Pengumuman.objects.create(judul="Pengumuman Uji", category=category)
        file_obj = FilePengumuman(pengumuman=announcement)
        file_obj.file.save(name, ContentFile(content), save=True)
        return announcement, file_obj


class CompressImageTests(TestCase):
    @staticmethod
    def image_file(mode, name):
        buffer = io.BytesIO()
        color = (255, 0, 0, 0) if mode == "RGBA" else (255, 0, 0)
        Image.new(mode, (10, 10), color).save(buffer, format="PNG")
        return ContentFile(buffer.getvalue(), name=name)

    def test_keep_alpha_preserves_transparency(self):
        result = compress_image(self.image_file("RGBA", "cutout.png"), keep_alpha=True)

        self.assertTrue(result.name.endswith(".webp"))
        with Image.open(result) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(image.mode, "RGBA")
            self.assertEqual(image.getpixel((0, 0))[3], 0)

    def test_keep_alpha_rgb_input_saved_as_webp(self):
        result = compress_image(self.image_file("RGB", "photo.png"), keep_alpha=True)

        self.assertTrue(result.name.endswith(".webp"))
        with Image.open(result) as image:
            self.assertEqual(image.format, "WEBP")

    def test_default_converts_to_jpeg(self):
        result = compress_image(self.image_file("RGB", "photo.png"))

        self.assertTrue(result.name.endswith(".jpg"))
        with Image.open(result) as image:
            self.assertEqual(image.format, "JPEG")

    def test_none_returns_none(self):
        self.assertIsNone(compress_image(None))


class DownloadTokenTests(BaseTest):
    def test_token_unique_and_valid(self):
        _, file_a = self.make_attachment("a.txt")
        _, file_b = self.make_attachment("b.txt")
        self.assertIsNotNone(file_a.download_token)
        self.assertNotEqual(file_a.download_token, file_b.download_token)

        response = self.client.get(f"/pengumuman/download/{file_a.download_token}/")
        self.assertEqual(response.status_code, 200)
        response.close()

    def test_numeric_id_and_random_token_rejected(self):
        _, file_obj = self.make_attachment()
        self.assertEqual(self.client.get(f"/pengumuman/download/{file_obj.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/pengumuman/download/{uuid.uuid4()}/").status_code, 404)


class UploadLimitTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user("staff", password="pass", is_staff=True)

    def test_limits_and_permissions(self):
        self.client.force_login(self.staff)
        small = SimpleUploadedFile("small.png", png_bytes(), content_type="image/png")
        self.assertEqual(self.client.post("/ckeditor5/image_upload/", {"upload": small}).status_code, 200)

        big = SimpleUploadedFile("big.png", png_bytes(6 * 1024 * 1024), content_type="image/png")
        self.assertEqual(self.client.post("/ckeditor5/image_upload/", {"upload": big}).status_code, 400)

        svg = SimpleUploadedFile("x.svg", b"<svg/>", content_type="image/svg+xml")
        self.assertEqual(self.client.post("/ckeditor5/image_upload/", {"upload": svg}).status_code, 400)

        self.client.logout()
        anon = SimpleUploadedFile("anon.png", png_bytes(), content_type="image/png")
        self.assertEqual(self.client.post("/ckeditor5/image_upload/", {"upload": anon}).status_code, 403)


class RateLimitTests(BaseTest):
    CONTACT = {"nama": "Uji", "email": "uji@example.com", "pesan": "Halo"}

    def test_contact_limit_and_get_bypass(self):
        statuses = [self.client.post("/kontak/", self.CONTACT).status_code for _ in range(6)]
        self.assertEqual(statuses[:5], [200] * 5)
        self.assertEqual(statuses[5], 429)
        self.assertEqual(self.client.get("/kontak/").status_code, 200)

        cache.clear()
        statuses = [self.client.get("/kontak/").status_code for _ in range(8)]
        self.assertTrue(all(code == 200 for code in statuses))

    def test_admin_login_limit(self):
        statuses = [
            self.client.post("/admin/login/", {"username": "x", "password": "y"}).status_code
            for _ in range(6)
        ]
        self.assertTrue(all(code != 429 for code in statuses[:5]))
        self.assertEqual(statuses[5], 429)


class ContactFormTests(BaseTest):
    def test_invalid_post_shows_error(self):
        response = self.client.post("/kontak/", {"nama": "", "email": "", "pesan": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mohon lengkapi data")


class FasilitasPaginationTests(BaseTest):
    def test_no_unordered_warning(self):
        jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        for index in range(8):
            FasilitasLab.objects.create(
                jurusan=jurusan,
                nama_lab=f"Lab {index}",
                deskripsi="uji",
                icon="science",
                warna_tema="primary",
            )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            response = self.client.get("/fasilitas/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([w for w in caught if issubclass(w.category, UnorderedObjectListWarning)], [])


class CacheKeyTests(TestCase):
    def test_keys_are_bounded_and_distinct(self):
        from .views import cache_key_for

        first = cache_key_for("berita", "a" * 5000, "kategori", "1")
        second = cache_key_for("berita", "b" * 5000, "kategori", "1")
        self.assertLessEqual(len(first), 40)
        self.assertNotEqual(first, second)
        self.assertNotIn("a" * 50, first)


class RichTextTests(TestCase):
    def render(self, payload):
        template = Template("{% load rich_text %}{{ value|rich_text }}")
        return template.render(Context({"value": payload}))

    def test_script_handlers_and_javascript_urls_removed(self):
        output = self.render(
            '<p onclick="evil()">A<script>alert(1)</script>'
            '<b>B</b><a href="javascript:alert(1)">x</a>'
            '<img src="javascript:alert(1)" onerror="evil()"></p>'
        )
        lowered = output.lower()
        self.assertNotIn("<script", lowered)
        self.assertNotIn("onclick", lowered)
        self.assertNotIn("onerror", lowered)
        self.assertNotIn("javascript:", lowered)
        self.assertIn("<b>B</b>", output)
        self.assertIn("<p>A", output)

    def test_allowed_markup_and_links_survive(self):
        output = self.render('<p>Halo <strong>dunia</strong> <a href="https://example.com">link</a></p>')
        self.assertIn("<strong>dunia</strong>", output)
        self.assertIn('href="https://example.com"', output)
        self.assertIn('rel="noopener noreferrer"', output)


class GaleriFotoModelTests(TestCase):
    def test_halaman_jurusan_requires_jurusan(self):
        foto = GaleriFoto(halaman=GaleriFoto.Halaman.JURUSAN, section=GaleriFoto.Section.HERO)

        with self.assertRaises(ValidationError) as raised:
            foto.clean()

        self.assertIn("jurusan", raised.exception.message_dict)

    def test_section_must_match_halaman(self):
        foto = GaleriFoto(halaman=GaleriFoto.Halaman.BERANDA, section=GaleriFoto.Section.GALERI)

        with self.assertRaises(ValidationError) as raised:
            foto.clean()

        self.assertIn("section", raised.exception.message_dict)

    def test_preserve_alpha_only_for_cutout_foto(self):
        foto = GaleriFoto(jenis=GaleriFoto.Jenis.CUTOUT)
        self.assertTrue(foto.preserve_alpha("foto"))
        self.assertFalse(foto.preserve_alpha("gambar_lain"))

        foto.jenis = GaleriFoto.Jenis.KEGIATAN
        self.assertFalse(foto.preserve_alpha("foto"))

    def test_staff_multiple_jurusan_and_not_produktif_by_default(self):
        jurusan_a = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        jurusan_b = Jurusan.objects.create(nama="TKJ", kode_jurusan="TKJ")
        guru = StaffDanGuru.objects.create(nama="Guru Uji", jabatan="Guru", deskripsi="-", pendidikan="S1")

        guru.jurusan.add(jurusan_a, jurusan_b)

        self.assertFalse(guru.is_produktif)
        self.assertEqual(guru.jurusan.count(), 2)


class GaleriFotoAdminTests(BaseTest):
    def test_inline_scopes_to_jurusan_and_limits_choices(self):
        request = RequestFactory().get("/admin/")
        request.user = User.objects.create_superuser("admin", "admin@example.com", "pass")
        jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        foto_jurusan = GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.JURUSAN, section=GaleriFoto.Section.HERO, jurusan=jurusan
        )
        GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.BERANDA, section=GaleriFoto.Section.HERO
        )

        inline = GaleriFotoInline(Jurusan, admin.site)

        self.assertEqual(list(inline.get_queryset(request)), [foto_jurusan])

        form = inline.get_formset(request).form
        self.assertEqual(form.base_fields["halaman"].choices, [(GaleriFoto.Halaman.JURUSAN, "Detail Jurusan")])
        self.assertEqual(
            [choice[0] for choice in form.base_fields["section"].choices],
            [GaleriFoto.Section.HERO, GaleriFoto.Section.GALERI],
        )


class GaleriFotoSignalTests(BaseTest):
    def test_save_and_delete_clear_cache(self):
        cache.set("galeri_probe", "x")
        foto = GaleriFoto.objects.create(halaman=GaleriFoto.Halaman.BERANDA, section=GaleriFoto.Section.HERO)
        self.assertIsNone(cache.get("galeri_probe"))

        cache.set("galeri_probe", "x")
        foto.delete()
        self.assertIsNone(cache.get("galeri_probe"))


class HomeViewTests(BaseTest):
    def test_home_context_uses_beranda_photos(self):
        for index in range(3):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.BERANDA,
                section=GaleriFoto.Section.HERO,
                urutan=index,
            )
        for index in range(2):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.BERANDA,
                section=GaleriFoto.Section.SAMBUTAN,
                urutan=index,
            )
        for index in range(3):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.BERANDA,
                section=GaleriFoto.Section.FILOSOFI,
                urutan=index,
            )
        jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.HERO,
            jurusan=jurusan,
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        foto_beranda = response.context["foto_beranda"]
        self.assertEqual(len(foto_beranda["hero"]), 1)
        self.assertTrue(
            all(foto.halaman == "beranda" and foto.section == "hero" for foto in foto_beranda["hero"])
        )
        self.assertIn(b"images/placeholder/talent.svg", response.content)

    def test_home_renders_only_active_kontak_sosial(self):
        KontakSosial.objects.create(
            nama="WhatsApp Uji", ikon="chat", url="https://wa.me/6281", posisi=KontakSosial.Posisi.ATAS
        )
        KontakSosial.objects.create(
            nama="Nonaktif Uji", ikon="link", url="https://example.com", aktif=False
        )

        response = self.client.get("/")

        self.assertContains(response, "WhatsApp Uji")
        self.assertNotContains(response, "Nonaktif Uji")


class GaleriFotoRenderTests(BaseTest):
    def test_cutout_renders_without_frame(self):
        GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.CUTOUT,
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
            foto=SimpleUploadedFile("cutout.png", rgba_png_bytes(), content_type="image/png"),
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"drop-shadow-[0_18px_28px_rgba(15,23,42,0.18)]", response.content)
        self.assertNotIn(b"border-4 border-surface shadow-sm", response.content)

    def test_kegiatan_renders_with_frame(self):
        GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.KEGIATAN,
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
            foto=SimpleUploadedFile("kegiatan.png", png_bytes(), content_type="image/png"),
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"border-4 border-surface shadow-sm", response.content)


class ProgramStudiDetailTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        self.jurusan_lain = Jurusan.objects.create(nama="Teknik Komputer Jaringan", kode_jurusan="TKJ")

        for index in range(2):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.JURUSAN,
                section=GaleriFoto.Section.HERO,
                jurusan=self.jurusan,
                urutan=index,
                foto=SimpleUploadedFile(f"hero-{index}.png", png_bytes(), content_type="image/png"),
            )
        for index in range(3):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.JURUSAN,
                section=GaleriFoto.Section.GALERI,
                jurusan=self.jurusan,
                urutan=index,
                caption=f"Kegiatan {index}",
                foto=SimpleUploadedFile(f"kegiatan-{index}.png", png_bytes(), content_type="image/png"),
            )
        GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.GALERI,
            jurusan=self.jurusan_lain,
            foto=SimpleUploadedFile("kegiatan-lain.png", png_bytes(), content_type="image/png"),
        )

        self.guru_a = StaffDanGuru.objects.create(
            nama="Guru A", jabatan="Guru Produktif", deskripsi="-", pendidikan="S1", is_produktif=True
        )
        self.guru_b = StaffDanGuru.objects.create(
            nama="Guru B", jabatan="Guru Produktif", deskripsi="-", pendidikan="S1", is_produktif=True
        )
        self.guru_a.jurusan.add(self.jurusan)
        self.guru_b.jurusan.add(self.jurusan)

        guru_lain = StaffDanGuru.objects.create(
            nama="Guru C", jabatan="Guru Produktif", deskripsi="-", pendidikan="S1", is_produktif=True
        )
        guru_lain.jurusan.add(self.jurusan_lain)

        guru_non_produktif = StaffDanGuru.objects.create(
            nama="Guru D", jabatan="Guru Umum", deskripsi="-", pendidikan="S1", is_produktif=False
        )
        guru_non_produktif.jurusan.add(self.jurusan)

    def test_detail_context_scopes_fotos_and_produktif_teachers(self):
        response = self.client.get(f"/program-studi/{self.jurusan.slug}/")

        self.assertEqual(response.status_code, 200)

        foto_jurusan = response.context["foto_jurusan"]
        self.assertEqual(len(foto_jurusan["hero"]), 2)
        self.assertEqual(len(foto_jurusan["galeri"]), 3)
        self.assertTrue(all(foto.jurusan_id == self.jurusan.id for foto in foto_jurusan["galeri"]))
        self.assertTrue(all(foto.section == "galeri" for foto in foto_jurusan["galeri"]))

        guru_produktif = list(response.context["guru_produktif"])
        self.assertEqual({guru.id for guru in guru_produktif}, {self.guru_a.id, self.guru_b.id})

    def test_detail_shows_empty_state_without_fotos_and_teachers(self):
        kosong = Jurusan.objects.create(nama="Jurusan Kosong", kode_jurusan="KOSONG")

        response = self.client.get(f"/program-studi/{kosong.slug}/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Foto kegiatan belum tersedia.")
        self.assertContains(response, "Data guru pengajar belum tersedia.")


class SeedDummyTests(TestCase):
    def setUp(self):
        self.jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")

    def test_seed_galeri_flags_only_staff_already_linked_to_jurusan(self):
        guru = StaffDanGuru.objects.create(
            nama="Guru Terhubung", jabatan="Guru Produktif", deskripsi="-", pendidikan="S1"
        )
        guru.jurusan.add(self.jurusan)
        guru_lepas = StaffDanGuru.objects.create(
            nama="Guru Lepas", jabatan="Guru Produktif", deskripsi="-", pendidikan="S1"
        )
        kepala = StaffDanGuru.objects.create(
            nama="Kepala Sekolah", jabatan="Kepala Sekolah", deskripsi="-", pendidikan="S1"
        )

        seed_galeri()

        guru.refresh_from_db()
        guru_lepas.refresh_from_db()
        kepala.refresh_from_db()
        self.assertTrue(guru.is_produktif)
        self.assertFalse(guru_lepas.is_produktif)
        self.assertFalse(kepala.is_produktif)
        self.assertEqual(guru_lepas.jurusan.count(), 0)
        self.assertEqual(kepala.jurusan.count(), 0)

    def test_seed_galeri_skips_flag_when_no_staff_linked(self):
        seed_galeri()

        self.assertFalse(StaffDanGuru.objects.filter(is_produktif=True).exists())

    def test_seed_galeri_twice_does_not_duplicate(self):
        seed_galeri()
        jumlah_pertama = GaleriFoto.objects.count()

        seed_galeri()

        self.assertGreater(jumlah_pertama, 0)
        self.assertEqual(GaleriFoto.objects.count(), jumlah_pertama)
        self.assertFalse(
            GaleriFoto.objects.filter(halaman=GaleriFoto.Halaman.JURUSAN, jurusan__isnull=True).exists()
        )
        self.assertEqual(GaleriFoto.objects.filter(halaman="beranda", section="hero").count(), 3)
        self.assertEqual(GaleriFoto.objects.filter(halaman="beranda", section="sambutan").count(), 2)
        self.assertEqual(GaleriFoto.objects.filter(halaman="beranda", section="filosofi").count(), 3)
        self.assertEqual(
            GaleriFoto.objects.filter(
                halaman="jurusan", section="galeri", jurusan=self.jurusan
            ).count(),
            2,
        )


class StrukturSekolahTests(BaseTest):
    def make_guru(self, nama, jabatan, **kwargs):
        return StaffDanGuru.objects.create(
            nama=nama, jabatan=jabatan, deskripsi="Bio singkat", pendidikan="S1", **kwargs
        )

    def make_node(self, nama, jabatan, **kwargs):
        return StrukturSekolah.objects.create(nama=nama, jabatan=jabatan, **kwargs)

    def test_renders_only_active_nodes_under_parent(self):
        root = self.make_node("Kepala Uji", "Kepala Sekolah")
        self.make_node("Waka Lama", "Wakil Kepala Sekolah", induk=root, aktif=False)
        self.make_node("Waka Baru", "Wakil Kepala Sekolah", induk=root, urutan=1)

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(response.status_code, 200)
        children = response.context["roots"][0].children
        self.assertEqual([node.nama for node in children], ["Waka Baru"])
        self.assertNotContains(response, "Waka Lama")

    def test_children_follow_urutan(self):
        root = self.make_node("Kepala Uji", "Kepala Sekolah")
        self.make_node("Anak Kedua", "Wakil Kepala Sekolah", induk=root, urutan=2)
        self.make_node("Anak Pertama", "Wakil Kepala Sekolah", induk=root, urutan=1)

        response = self.client.get("/struktur-sekolah/")

        children = response.context["roots"][0].children
        self.assertEqual([node.nama for node in children], ["Anak Pertama", "Anak Kedua"])

    def test_kaprodi_listed_outside_pimpinan_tree(self):
        root = self.make_node("Kepala Uji", "Kepala Sekolah")
        waka = self.make_node("Waka Akademik", "Wakil Kepala Sekolah Bidang Akademik", induk=root)
        self.make_node("Kaprodi Uji", "Ketua Program Keahlian RPL", induk=waka)

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual([node.nama for node in response.context["kaprodi"]], ["Kaprodi Uji"])
        self.assertContains(response, "Kaprodi Uji")

    def test_cycle_is_not_rendered_and_page_still_responds(self):
        first = self.make_node("Node A", "Jabatan A")
        second = self.make_node("Node B", "Jabatan B")
        StrukturSekolah.objects.filter(pk=first.pk).update(induk=second)
        StrukturSekolah.objects.filter(pk=second.pk).update(induk=first)

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["roots"], [])
        self.assertContains(response, "Struktur belum diatur")

    def test_linked_guru_exposes_modal_data(self):
        guru = self.make_guru("Guru Uji", "Kepala Sekolah")
        self.make_node("Guru Uji", "Kepala Sekolah", guru=guru)

        response = self.client.get("/struktur-sekolah/")

        self.assertContains(response, "data-struktur-trigger")
        self.assertContains(response, 'data-nama="Guru Uji"')
        self.assertContains(response, 'data-deskripsi="Bio singkat"')
        self.assertContains(response, 'id="struktur-modal"')

    def test_node_without_guru_is_not_a_modal_trigger(self):
        self.make_node("Tanpa Guru", "Jabatan Uji")

        response = self.client.get("/struktur-sekolah/")

        self.assertContains(response, "Tanpa Guru")
        self.assertNotContains(response, 'data-nama="Tanpa Guru"')

    def test_groups_kaprodi_teachers_and_tata_usaha(self):
        from otak_aplikasi.models import Jurusan, MataPelajaran

        jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak Uji", kode_jurusan="RPLUJI"
        )
        mapel = MataPelajaran.objects.create(nama="Pemrograman Uji")
        root = self.make_node("Kepala Uji", "Kepala Sekolah")
        waka = self.make_node(
            "Waka Kurikulum Uji",
            "Wakil Kepala Sekolah Bidang Kurikulum",
            induk=root,
            urutan=1,
        )
        kaprodi_guru = self.make_guru("Kaprodi Uji", "Ketua Program Keahlian RPLUJI")
        kaprodi_guru.jurusan.add(jurusan)
        self.make_node(
            "Kaprodi Uji",
            "Ketua Program Keahlian RPLUJI",
            induk=waka,
            guru=kaprodi_guru,
        )
        guru = self.make_guru("Guru Uji", "Guru Mata Pelajaran")
        guru.jurusan.add(jurusan)
        guru.mata_pelajaran.add(mapel)
        tu = self.make_node("Kepala TU Uji", "Kepala Tata Usaha", induk=root)
        staff = self.make_node("Staf TU Uji", "Staf Tata Usaha", induk=tu)

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(response.status_code, 200)
        unit = response.context["jurusan_units"][0]
        self.assertEqual(unit["jurusan"], jurusan)
        self.assertEqual(unit["mapel_groups"][0]["nama"], "Pemrograman Uji")
        self.assertEqual(unit["mapel_groups"][0]["guru"], [guru])
        self.assertEqual(response.context["tata_usaha"], tu)
        self.assertEqual(response.context["tata_usaha_staff"], [staff])
        self.assertContains(response, "Guru Uji")
        teacher = response.context["teacher_cards"][0]
        self.assertEqual(teacher["guru"], guru)
        self.assertEqual(teacher["mapel"], "Pemrograman Uji")

    def test_guru_pagination_and_filters(self):
        from otak_aplikasi.models import Jurusan, MataPelajaran

        self.make_node("Kepala Uji", "Kepala Sekolah")
        jurusan = Jurusan.objects.create(
            nama="Jurusan Filter Uji", kode_jurusan="FIL"
        )
        mapel_produktif = MataPelajaran.objects.create(nama="Mapel Produktif Uji")
        mapel_umum = MataPelajaran.objects.create(nama="Mapel Umum Uji")
        for index in range(14):
            guru = self.make_guru(
                f"Guru Produktif {index:02d}",
                "Guru Mata Pelajaran",
                is_produktif=True,
            )
            guru.jurusan.add(jurusan)
            guru.mata_pelajaran.add(mapel_produktif)
        guru_umum = self.make_guru(
            "Guru Umum Uji", "Guru Mata Pelajaran", is_produktif=False
        )
        guru_umum.mata_pelajaran.add(mapel_umum)

        response = self.client.get("/struktur-sekolah/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["teacher_cards"]), 12)
        self.assertEqual(response.context["guru_total"], 15)
        self.assertEqual(response.context["guru_page_obj"].paginator.num_pages, 2)

        response = self.client.get("/struktur-sekolah/?guru_page=2")
        self.assertEqual(
            [item["guru"].nama for item in response.context["teacher_cards"]],
            ["Guru Produktif 12", "Guru Produktif 13", "Guru Umum Uji"],
        )

        response = self.client.get("/struktur-sekolah/?guru_jenis=umum")
        self.assertEqual(
            [item["guru"].nama for item in response.context["teacher_cards"]],
            ["Guru Umum Uji"],
        )
        self.assertContains(response, "Guru Umum Uji")
        self.assertNotContains(response, "Guru Produktif 00")

        response = self.client.get(
            f"/struktur-sekolah/?guru_jurusan={jurusan.id}"
            "&guru_mapel=Mapel+Produktif+Uji&guru_q=01"
        )
        self.assertEqual(
            [item["guru"].nama for item in response.context["teacher_cards"]],
            ["Guru Produktif 01"],
        )
        self.assertContains(response, 'value="Mapel Produktif Uji" selected')
        self.assertContains(response, 'id="guru-filter-toggle"')
        self.assertContains(response, 'aria-controls="guru-filter-panel"')
        self.assertContains(response, 'id="guru-filter-panel"')

    def test_clean_rejects_self_as_parent(self):
        node = self.make_node("Kepala Uji", "Kepala Sekolah")
        node.induk = node

        with self.assertRaises(ValidationError):
            node.clean()

    def test_foto_src_falls_back_to_guru_image(self):
        guru = self.make_guru("Guru Uji", "Kepala Sekolah")
        guru.image.save("guru.png", ContentFile(png_bytes()), save=True)
        node = self.make_node("Guru Uji", "Kepala Sekolah", guru=guru)

        self.assertEqual(node.foto_src, guru.image.url)


class MediaTraversalTests(BaseTest):
    def test_public_media_and_blocked_attachments(self):
        upload_dir = os.path.join(TEMP_MEDIA, "uploads")
        os.makedirs(upload_dir, exist_ok=True)
        with open(os.path.join(upload_dir, "ok.txt"), "w", encoding="utf-8") as handle:
            handle.write("ok")

        self.assertEqual(self.client.get("/media/uploads/ok.txt").status_code, 200)

        from web_smknj.urls import serve_media

        request = RequestFactory().get("/media/x")
        for path in (
            "pengumuman/files/a.txt",
            "pengumuman\\files\\a.txt",
            "pengumuman/files/../../../web_smknj/settings.py",
        ):
            with self.subTest(path=path):
                with self.assertRaises(Http404):
                    serve_media(request, path)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)
        super().tearDownClass()
