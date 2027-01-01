import io
import os
import shutil
import tempfile
import uuid
import warnings

from datetime import datetime, time, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from PIL import Image

from django.contrib.auth.models import User
from django.contrib import admin
from django.core import mail
from django.core.exceptions import ValidationError
from django.template import Context, Template
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.paginator import UnorderedObjectListWarning
from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    AnggotaTimRedaksi,
    FasilitasLab,
    FilePengumuman,
    FotoKegiatan,
    FotoTalent,
    GaleriFoto,
    IdentitasSekolah,
    Jurusan,
    Kelas,
    JadwalPelajaran,
    KontakSosial,
    Layanan,
    MataPelajaran,
    MitraIndustri,
    Pengumuman,
    StaffDanGuru,
    StrukturSekolah,
    TimRedaksi,
    categoryPengumuman,
    ektra,
    ektraCategory,
    news,
    newsCategory,
)
from .utils import compress_image
from .admin import (
    FotoKegiatanInline,
    FotoKegiatanInlineForm,
    FotoTalentInline,
    FotoTalentInlineForm,
)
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


def make_node(guru, induk=None, aktif=True):
    return StrukturSekolah.objects.create(guru=guru, induk=induk, aktif=aktif)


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


class TimRedaksiModelTests(BaseTest):
    def test_tim_has_ordered_members(self):
        tim = TimRedaksi.objects.create(nama="Redaksi Uji", deskripsi="Tim uji")
        kedua = AnggotaTimRedaksi.objects.create(
            nama="Budi", job="Layouter", urutan=2
        )
        pertama = AnggotaTimRedaksi.objects.create(
            nama="Ani", job="Penulis", urutan=1
        )
        tim.anggota.add(kedua, pertama)

        self.assertEqual(str(tim), "Redaksi Uji")
        self.assertEqual(list(pertama.tim_redaksi.all()), [tim])
        self.assertEqual(list(tim.anggota.all()), [pertama, kedua])

    def test_news_can_reference_tim_and_members(self):
        tim = TimRedaksi.objects.create(nama="Redaksi Uji")
        anggota = AnggotaTimRedaksi.objects.create(nama="Ani", job="Penulis")
        tim.anggota.add(anggota)
        kategori = newsCategory.objects.create(name="Umum")
        berita = news.objects.create(
            title="Berita Redaksi", category=kategori, tim_redaksi=tim
        )

        self.assertEqual(berita.tim_redaksi, tim)
        self.assertEqual(list(tim.anggota.all()), [anggota])

    def test_logo_upload_preserves_alpha_and_is_renamed(self):
        tim = TimRedaksi.objects.create(
            nama="Redaksi Logo",
            logo=SimpleUploadedFile(
                "logo-asli.png", rgba_png_bytes(), content_type="image/png"
            ),
        )

        self.assertTrue(tim.preserve_alpha("logo"))
        self.assertFalse(tim.preserve_alpha("nama"))
        self.assertTrue(tim.logo.name.startswith("tim_redaksi/logos/"))
        self.assertNotIn("logo-asli", tim.logo.name)
        self.assertTrue(tim.logo.name.endswith(".webp"))
        with Image.open(tim.logo.path) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(image.mode, "RGBA")
            self.assertEqual(image.getpixel((0, 0))[3], 0)

    def test_member_photo_upload_is_renamed(self):
        anggota = AnggotaTimRedaksi.objects.create(
            nama="Ani",
            job="Penulis",
            foto=SimpleUploadedFile(
                "foto-asli.png", png_bytes(), content_type="image/png"
            ),
        )

        self.assertFalse(anggota.preserve_alpha("foto"))
        self.assertTrue(anggota.foto.name.startswith("tim_redaksi/anggota/"))
        self.assertNotIn("foto-asli", anggota.foto.name)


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


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class UploadFilenameTests(TestCase):
    def _upload(self, name="foto-asli.png"):
        return SimpleUploadedFile(name, png_bytes(), content_type="image/png")

    def test_image_upload_is_renamed_and_unique(self):
        first = Jurusan.objects.create(
            nama="RPL A", kode_jurusan="RPL", gambar_utama=self._upload()
        )
        second = Jurusan.objects.create(
            nama="RPL B", kode_jurusan="RPL", gambar_utama=self._upload()
        )

        for obj in (first, second):
            self.assertTrue(obj.gambar_utama.name.startswith("jurusan/images/"))
            self.assertNotIn("foto-asli", obj.gambar_utama.name)
            self.assertTrue(obj.gambar_utama.name.endswith(".jpg"))
        self.assertNotEqual(first.gambar_utama.name, second.gambar_utama.name)

    def test_cutout_upload_is_renamed_with_webp_extension(self):
        talent = GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.CUTOUT,
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
            foto=SimpleUploadedFile(
                "talent-asli.png", rgba_png_bytes(), content_type="image/png"
            ),
        )

        self.assertTrue(talent.foto.name.startswith("galeri/"))
        self.assertNotIn("talent-asli", talent.foto.name)
        self.assertTrue(talent.foto.name.endswith(".webp"))

    def test_attachment_upload_is_renamed(self):
        category = categoryPengumuman.objects.create(nama="Umum")
        announcement = Pengumuman.objects.create(judul="Uji", category=category)
        attachment = FilePengumuman(pengumuman=announcement)
        attachment.file.save(
            "rahasia-sekolah.pdf", ContentFile(b"%PDF-1.4"), save=True
        )

        self.assertTrue(attachment.file.name.startswith("pengumuman/files/"))
        self.assertNotIn("rahasia-sekolah", attachment.file.name)
        self.assertTrue(attachment.file.name.endswith(".pdf"))

    def test_jurusan_logo_upload_preserves_alpha_and_is_renamed(self):
        jurusan = Jurusan.objects.create(
            nama="RPL Logo",
            kode_jurusan="RPL",
            logo=SimpleUploadedFile(
                "logo-asli.png", rgba_png_bytes(), content_type="image/png"
            ),
        )

        self.assertTrue(jurusan.logo.name.startswith("jurusan/logos/"))
        self.assertNotIn("logo-asli", jurusan.logo.name)
        self.assertTrue(jurusan.logo.name.endswith(".webp"))
        with Image.open(jurusan.logo.path) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(image.mode, "RGBA")
            self.assertEqual(image.getpixel((0, 0))[3], 0)


class JurusanLogoDisplayTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            slug="rpl-logo-uji",
            logo=SimpleUploadedFile(
                "logo-rpl.png", rgba_png_bytes(), content_type="image/png"
            ),
        )
        self.jurusan_lain = Jurusan.objects.create(
            nama="Teknik Komputer Jaringan",
            kode_jurusan="TKJ",
            slug="tkj-logo-uji",
            logo=SimpleUploadedFile(
                "logo-tkj.png", rgba_png_bytes(), content_type="image/png"
            ),
        )

    def assertJurusanLogo(self, html, jurusan):
        self.assertIn(f'src="{jurusan.logo.url}"', html)
        self.assertIn(f'alt="Logo {jurusan.nama}"', html)

    def test_jurusan_without_logo_uses_fallback_placeholder(self):
        Jurusan.objects.create(
            nama="Tanpa Logo",
            kode_jurusan="TL",
            slug="tanpa-logo-uji",
        )

        response = self.client.get("/program-studi/")
        html = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertIn("Tanpa Logo", html)
        self.assertIn("jurusan-logo-fallback", html)

    def test_navbar_program_menu_links_to_program_keahlian_without_jurusan_list(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        desktop_menu = html.split('id="program-menu"', 1)[1].split(
            "<!-- Dropdown: Informasi -->", 1
        )[0]
        mobile_menu = html.split('id="mobile-menu-program"', 1)[1].split(
            "<!-- Mobile Dropdown: Informasi -->", 1
        )[0]
        for menu in (desktop_menu, mobile_menu):
            self.assertIn("Program Keahlian", menu)
            self.assertNotIn("Semua Program Studi", menu)
            self.assertNotIn("Belum ada jurusan", menu)
            self.assertNotIn(self.jurusan.slug, menu)
            self.assertNotIn(self.jurusan_lain.slug, menu)
            self.assertNotIn("jurusan-logo", menu)
            self.assertNotIn('alt="Logo', menu)

    def test_program_studi_index_includes_logo_in_cards_tabs_and_content(self):
        response = self.client.get("/program-studi/")

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for jurusan in (self.jurusan, self.jurusan_lain):
            self.assertJurusanLogo(html, jurusan)
            self.assertGreaterEqual(html.count(f'src="{jurusan.logo.url}"'), 4)

    def test_detail_jurusan_includes_current_and_related_logos(self):
        response = self.client.get(f"/program-studi/{self.jurusan.slug}/")

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertJurusanLogo(html, self.jurusan)
        self.assertJurusanLogo(html, self.jurusan_lain)

    def test_search_results_include_jurusan_logo(self):
        response = self.client.get(reverse("global_search"), {"q": "Rekayasa"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'src="{self.jurusan.logo.url}"')
        self.assertContains(response, 'alt="Logo Rekayasa Perangkat Lunak"')

    def test_struktur_and_fasilitas_include_jurusan_logo(self):
        guru = StaffDanGuru.objects.create(
            nama="Kaprodi Uji",
            jabatan="Ketua Program Keahlian RPL",
            deskripsi="-",
            pendidikan="S1",
        )
        guru.jurusan.add(self.jurusan)
        self.jurusan.kaprodi = guru
        self.jurusan.save()
        make_node(guru)
        FasilitasLab.objects.create(
            jurusan=self.jurusan,
            nama_lab="Lab RPL",
            deskripsi="Laboratorium uji.",
        )

        struktur = self.client.get(reverse("struktur_sekolah"))
        fasilitas = self.client.get(reverse("facilities"))

        self.assertEqual(struktur.status_code, 200)
        self.assertEqual(fasilitas.status_code, 200)
        self.assertJurusanLogo(struktur.content.decode(), self.jurusan)
        self.assertJurusanLogo(fasilitas.content.decode(), self.jurusan)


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
            self.client.post("/superlog/login/", {"username": "x", "password": "y"}).status_code
            for _ in range(6)
        ]
        self.assertTrue(all(code != 429 for code in statuses[:5]))
        self.assertEqual(statuses[5], 429)


class ContactFormTests(BaseTest):
    CONTACT = {
        "nama": "Uji",
        "email": "uji@example.com",
        "telepon": "+62 811",
        "subjek": "informasi",
        "pesan": "Halo sekolah",
    }

    def setUp(self):
        super().setUp()
        KontakSosial.objects.all().delete()
        IdentitasSekolah.objects.all().delete()

    def test_invalid_post_shows_error(self):
        response = self.client.post("/kontak/", {"nama": "", "email": "", "pesan": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mohon lengkapi data")

    def test_kontak_context_tautan_lokasi_sama_di_semua_jalur(self):
        IdentitasSekolah.objects.create(
            nama="Sekolah Uji",
            nomer_telepon="+62 811-222",
            email="info@example.com",
            alamat="Jl. Uji",
            desa="Desa",
            kecamatan="Kec",
            kota="Kota",
        )
        lokasi_url = "https://www.google.com/maps/place/SMK+Nurul+Jadid/"
        KontakSosial.objects.create(
            nama="Peta",
            ikon="location_on",
            url=lokasi_url,
            posisi=KontakSosial.Posisi.BAWAH,
        )
        KontakSosial.objects.create(
            nama="Nonaktif",
            ikon="link",
            url="https://www.google.com/maps/place/Nonaktif/",
            aktif=False,
        )

        get_response = self.client.get("/kontak/")
        invalid_response = self.client.post(
            "/kontak/", {"nama": "", "email": "", "pesan": ""}
        )
        with override_settings(RECIPIENT_ADDRESS="tujuan@example.com"):
            success_response = self.client.post("/kontak/", self.CONTACT)

        self.assertEqual(get_response.context["tautan_lokasi"], lokasi_url)
        self.assertEqual(invalid_response.context["tautan_lokasi"], lokasi_url)
        self.assertEqual(success_response.context["tautan_lokasi"], lokasi_url)
        self.assertContains(get_response, f'href="{lokasi_url}"')
        self.assertContains(get_response, "Lihat Lokasi")
        self.assertContains(get_response, "Kanal Lain")

    def test_kontak_menyembunyikan_data_kosong_dan_menghapus_jam_operasional(self):
        IdentitasSekolah.objects.create(nama="Sekolah Uji")

        response = self.client.get("/kontak/")
        html = response.content.decode()

        self.assertIsNone(response.context["tautan_lokasi"])
        self.assertNotContains(response, "Jam Operasional")
        self.assertNotContains(response, "Lihat Lokasi")
        self.assertNotContains(response, "Kanal Lain")
        self.assertNotContains(response, "+62 812-5907-5405")
        self.assertNotContains(response, "smknurja.paiton@gmail.com")
        self.assertNotContains(
            response,
            "Jl. Kyai Haji Mun'im, Karanganyar, Kec. Paiton, Kabupaten Probolinggo, Jawa Timur 67291",
        )
        self.assertNotIn("Tel:", html)

    def test_kontak_menampilkan_alamat_sebagai_tautan_hanya_bila_ada_tautan_lokasi(self):
        IdentitasSekolah.objects.create(
            nama="Sekolah Uji",
            alamat="Jl. Alamat Uji",
            desa="Desa Uji",
            kecamatan="Kec Uji",
            kota="Kota Uji",
        )

        without_lokasi = self.client.get("/kontak/")
        self.assertContains(without_lokasi, "Jl. Alamat Uji, Desa Uji, Kec Uji, Kota Uji")
        self.assertNotContains(
            without_lokasi, 'href="https://www.google.com/maps/place/'
        )
        self.assertNotContains(without_lokasi, "Lihat Lokasi")

        lokasi_url = "https://www.google.com/maps/place/SMK+Nurul+Jadid/"
        KontakSosial.objects.create(
            nama="Lokasi",
            ikon="location_on",
            url=lokasi_url,
            posisi=KontakSosial.Posisi.BAWAH,
        )
        with_lokasi = self.client.get("/kontak/")
        self.assertContains(with_lokasi, f'href="{lokasi_url}"')
        self.assertContains(with_lokasi, "Lihat Lokasi")

    def test_kontak_menampilkan_telepon_email_dan_alamat_identitas(self):
        IdentitasSekolah.objects.create(
            nama="Sekolah Uji",
            nomer_telepon="+62 811-333",
            email="identitas@example.com",
            alamat="Jl. Alamat Uji",
            desa="Desa Uji",
            kecamatan="Kec Uji",
            kota="Kota Uji",
        )

        response = self.client.get("/kontak/")

        self.assertContains(response, 'href="tel:+62 811-333"')
        self.assertContains(response, 'href="mailto:identitas@example.com"')
        self.assertContains(response, "Jl. Alamat Uji, Desa Uji, Kec Uji, Kota Uji")
        self.assertNotContains(response, "Kanal Lain")

    def test_kontak_mengirim_ke_recipient_address_bila_terisi(self):
        IdentitasSekolah.objects.create(email="identitas@example.com")
        mail.outbox.clear()

        with override_settings(RECIPIENT_ADDRESS="tujuan@example.com"):
            response = self.client.post("/kontak/", self.CONTACT)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["tujuan@example.com"])

    def test_kontak_mengirim_ke_email_identitas_bila_recipient_kosong(self):
        IdentitasSekolah.objects.create(email="identitas@example.com")
        mail.outbox.clear()

        with override_settings(RECIPIENT_ADDRESS=""):
            response = self.client.post("/kontak/", self.CONTACT)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["identitas@example.com"])

    def test_kontak_tanpa_tujuan_email_tidak_mengirim_dan_menampilkan_error(self):
        mail.outbox.clear()

        with override_settings(RECIPIENT_ADDRESS=""):
            with patch("django.core.mail.EmailMessage.send") as send:
                response = self.client.post("/kontak/", self.CONTACT)

        self.assertEqual(response.status_code, 200)
        send.assert_not_called()
        self.assertContains(response, "Maaf, terjadi kesalahan saat mengirim pesan")


class KontakBerandaTemplateTests(BaseTest):
    def setUp(self):
        super().setUp()
        KontakSosial.objects.all().delete()
        IdentitasSekolah.objects.all().delete()

    def test_beranda_memakai_kontak_lingkaran_dari_kanal_dan_identitas(self):
        IdentitasSekolah.objects.create(
            nama="Sekolah Uji",
            nomer_telepon="+62 812",
            email="info@example.com",
        )
        KontakSosial.objects.create(
            nama="WhatsApp Uji",
            ikon="chat",
            url="https://wa.me/6281",
            posisi=KontakSosial.Posisi.ATAS,
        )
        KontakSosial.objects.create(
            nama="Nonaktif Uji",
            ikon="link",
            url="https://example.com/nonaktif",
            aktif=False,
        )

        response = self.client.get("/")
        items = response.context["kontak_lingkaran"]

        self.assertEqual(
            [item.nama for item in items],
            ["WhatsApp Uji", "Telepon", "Email"],
        )
        self.assertEqual(items[0].posisi_class, KontakSosial.POSISI_CLASS["atas"])
        self.assertEqual(items[1].url, "tel:+62 812")
        self.assertEqual(items[1].ikon, "call")
        self.assertEqual(items[1].posisi_class, KontakSosial.POSISI_CLASS["kiri_atas"])
        self.assertEqual(items[2].url, "mailto:info@example.com")
        self.assertEqual(items[2].ikon, "mail")
        self.assertEqual(items[2].posisi_class, KontakSosial.POSISI_CLASS["kiri_bawah"])
        self.assertContains(response, "WhatsApp Uji")
        self.assertNotContains(response, "Nonaktif Uji")
        self.assertContains(response, f'href="tel:+62 812"')
        self.assertContains(response, f'href="mailto:info@example.com"')
        for posisi_class in (
            KontakSosial.POSISI_CLASS["atas"],
            KontakSosial.POSISI_CLASS["kiri_atas"],
            KontakSosial.POSISI_CLASS["kiri_bawah"],
        ):
            with self.subTest(posisi_class=posisi_class):
                self.assertIn(posisi_class, response.content.decode())

    def test_beranda_menyembunyikan_item_sintetis_kosong(self):
        IdentitasSekolah.objects.create(nama="Sekolah Uji")
        KontakSosial.objects.create(
            nama="YouTube Uji",
            ikon="smart_display",
            url="https://youtube.com/@uji",
            posisi=KontakSosial.Posisi.KANAN_BAWAH,
        )

        response = self.client.get("/")

        self.assertEqual(
            [item.nama for item in response.context["kontak_lingkaran"]],
            ["YouTube Uji"],
        )
        self.assertNotContains(response, 'aria-label="Telepon SMK Nurul Jadid"')
        self.assertNotContains(response, 'aria-label="Email SMK Nurul Jadid"')

    def test_navbar_dan_footer_memakai_kanal_aktif_dan_identitas(self):
        KontakSosial.objects.create(
            nama="Kanal Aktif Uji",
            ikon="public",
            url="https://contoh.example/aktif",
            posisi=KontakSosial.Posisi.ATAS,
        )
        KontakSosial.objects.create(
            nama="Kanal Mati Uji",
            ikon="block",
            url="https://contoh.example/mati",
            aktif=False,
        )
        IdentitasSekolah.objects.create(
            nama="Sekolah Identitas Uji",
            alamat="Jl. Alamat Uji",
            desa="Desa Uji",
            kecamatan="Kec Uji",
            kota="Kota Uji",
            nomer_telepon="+62 811-222",
            email="identitas@example.com",
        )

        response = self.client.get("/")
        html = response.content.decode()

        self.assertContains(response, "https://contoh.example/aktif")
        self.assertContains(
            response,
            'href="https://contoh.example/aktif" target="_blank" rel="noopener noreferrer"',
        )
        self.assertNotContains(response, "https://contoh.example/mati")
        self.assertNotContains(response, "Kanal Mati Uji")
        self.assertIn("Jl. Alamat Uji, Desa Uji, Kec Uji, Kota Uji", html)
        self.assertIn("+62 811-222", html)
        self.assertIn("identitas@example.com", html)

    def test_navbar_dan_footer_menyembunyikan_kanal_dan_fallback_hardcode(self):
        response = self.client.get("/")
        html = response.content.decode()

        self.assertNotIn("https://wa.me/6281259075405", html)
        self.assertNotIn("https://www.instagram.com/smknuruljadid/", html)
        self.assertNotIn("https://www.youtube.com/@smknuruljadid", html)
        self.assertNotIn("smknurja.paiton@gmail.com", html)
        self.assertNotIn("+62 812-5907-5405", html)
        self.assertNotIn(
            "Jl. KH. Zaini Mun'im, Karanganyar, Paiton, Probolinggo", html
        )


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


class BeritaPaginationTests(BaseTest):
    def setUp(self):
        super().setUp()
        category = newsCategory.objects.create(name="Kegiatan", slug="kegiatan")
        base = timezone.now()
        for index in range(9):
            item = news.objects.create(
                title=f"Berita Uji {index + 1}",
                content="Isi berita uji",
                category=category,
            )
            news.objects.filter(pk=item.pk).update(created_at=base - timedelta(minutes=index))

    def test_full_page_wraps_results_for_in_place_pagination(self):
        response = self.client.get(reverse("berita"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="berita-title"')
        self.assertContains(response, "data-berita-results")
        self.assertContains(response, "data-berita-pagination")
        self.assertContains(response, "js/berita-pagination.js")
        self.assertContains(response, "Berita Uji 1")

    def test_fetch_request_returns_results_partial_only(self):
        response = self.client.get(
            reverse("berita"), {"page": 2}, HTTP_X_REQUESTED_WITH="fetch"
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "<!DOCTYPE html>")
        self.assertNotContains(response, 'id="berita-title"')
        self.assertContains(response, "Berita Uji 8")
        self.assertContains(response, "Berita Uji 9")
        self.assertNotContains(response, "Berita Uji 1")
        self.assertContains(response, "data-berita-pagination")
        self.assertContains(response, "Halaman 2 dari 2")

    def test_fetch_partial_keeps_search_and_category_links(self):
        response = self.client.get(
            reverse("berita"),
            {"search": "Uji", "kategori": "kegiatan", "page": 2},
            HTTP_X_REQUESTED_WITH="fetch",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(response.context["page_obj"].paginator.count, 9)
        self.assertContains(response, "search=Uji")
        self.assertContains(response, "kategori=kegiatan")
        self.assertNotContains(response, "<!DOCTYPE html>")

    def test_fetch_partial_works_after_full_page_is_cached(self):
        self.client.get(reverse("berita"), {"page": 2})
        response = self.client.get(
            reverse("berita"), {"page": 2}, HTTP_X_REQUESTED_WITH="fetch"
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="berita-title"')
        self.assertContains(response, "Berita Uji 8")

    def test_other_requested_with_header_still_returns_full_page(self):
        response = self.client.get(
            reverse("berita"), {"page": 2}, HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="berita-title"')
        self.assertContains(response, "Berita Uji 8")


class BeritaRedaksiDetailTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.kategori = newsCategory.objects.create(name="Kegiatan")
        self.tim = TimRedaksi.objects.create(
            nama="Redaksi SMK Uji",
            deskripsi="Tim redaksi uji",
            logo="tim_redaksi/logos/logo.png",
        )

    def _buat_berita(self, **overrides):
        data = {
            "title": "Berita Redaksi",
            "content": "Isi berita",
            "category": self.kategori,
        }
        data.update(overrides)
        return news.objects.create(**data)

    def test_detail_shows_team_logo_active_members_and_modal_data(self):
        berita = self._buat_berita(tim_redaksi=self.tim)
        kedua = AnggotaTimRedaksi.objects.create(
            nama="Budi",
            job="Layouter",
            foto="tim_redaksi/anggota/budi.jpg",
            deskripsi="Mengatur tata letak.",
            urutan=2,
        )
        pertama = AnggotaTimRedaksi.objects.create(
            nama="Ani",
            job="Penulis",
            foto="tim_redaksi/anggota/ani.jpg",
            deskripsi="Menulis berita.",
            kontak="Instagram: @ani_redaksi",
            urutan=1,
        )
        nonaktif = AnggotaTimRedaksi.objects.create(
            nama="Anggota Nonaktif",
            job="Editor",
            kontak="Tidak terlihat",
            urutan=0,
            aktif=False,
        )
        self.tim.anggota.add(kedua, pertama, nonaktif)

        response = self.client.get(reverse("news_detail", args=[berita.slug]))
        html = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'src="{self.tim.logo.url}"')
        self.assertContains(response, f'alt="Logo {self.tim.nama}"')
        self.assertContains(response, self.tim.nama)
        self.assertContains(response, "Dikerjakan oleh")
        self.assertNotContains(response, "Redaksi SMK Nurul Jadid")
        self.assertContains(response, "Ani")
        self.assertContains(response, "Penulis")
        self.assertContains(response, "Budi")
        self.assertContains(response, "Layouter")
        self.assertNotContains(response, "Anggota Nonaktif")
        self.assertContains(response, 'id="redaksi-modal"')
        self.assertContains(response, "data-redaksi-trigger")
        self.assertContains(response, 'data-nama="Ani"')
        self.assertContains(response, 'data-job="Penulis"')
        self.assertContains(response, f'data-foto="{pertama.foto.url}"')
        self.assertContains(response, f'data-tim="{self.tim.nama}"')
        self.assertContains(response, 'data-deskripsi="Menulis berita."')
        self.assertContains(response, 'data-kontak="Instagram: @ani_redaksi"')
        self.assertContains(response, 'id="redaksi-modal-kontak"')
        self.assertNotContains(response, "Tidak terlihat")
        self.assertLess(html.index("Ani"), html.index("Budi"))
        self.assertEqual(
            [anggota.pk for anggota in response.context["berita"].anggota_aktif],
            [pertama.pk, kedua.pk],
        )

    def test_detail_shows_all_active_members_beyond_four(self):
        berita = self._buat_berita(tim_redaksi=self.tim)
        anggota = []
        for index in range(1, 7):
            item = AnggotaTimRedaksi.objects.create(
                nama=f"Anggota {index}",
                job=f"Peran {index}",
                urutan=index,
            )
            anggota.append(item)
        self.tim.anggota.add(*anggota)

        response = self.client.get(reverse("news_detail", args=[berita.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item.pk for item in response.context["berita"].anggota_aktif],
            [item.pk for item in anggota],
        )
        for item in anggota:
            self.assertContains(response, item.nama)
            self.assertContains(response, item.job)

    def test_detail_without_team_uses_static_fallback(self):
        berita = self._buat_berita()

        response = self.client.get(reverse("news_detail", args=[berita.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Redaksi SMK Nurul Jadid")
        self.assertContains(response, "Berita Sekolah")
        self.assertNotContains(response, "Dikerjakan oleh")
        self.assertNotContains(response, 'id="redaksi-modal"')

    def test_detail_with_team_without_active_members_hides_member_section(self):
        berita = self._buat_berita(tim_redaksi=self.tim)
        nonaktif = AnggotaTimRedaksi.objects.create(
            nama="Nonaktif", job="Editor", aktif=False
        )
        self.tim.anggota.add(nonaktif)

        response = self.client.get(reverse("news_detail", args=[berita.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.tim.nama)
        self.assertContains(response, f'src="{self.tim.logo.url}"')
        self.assertNotContains(response, "Dikerjakan oleh")
        self.assertNotContains(response, 'id="redaksi-modal"')

    def test_member_text_with_quotes_and_newlines_is_escaped(self):
        berita = self._buat_berita(tim_redaksi=self.tim)
        anggota = AnggotaTimRedaksi.objects.create(
            nama='Ani "A"',
            job="Penulis & Editor",
            deskripsi='Baris pertama\nBaris "kedua" <b>x</b>',
            kontak='GitHub: "ani" <script>',
        )
        self.tim.anggota.add(anggota)

        response = self.client.get(reverse("news_detail", args=[berita.slug]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-nama="Ani &quot;A&quot;"')
        self.assertContains(response, 'data-job="Penulis &amp; Editor"')
        self.assertContains(response, 'data-kontak="GitHub: &quot;ani&quot; &lt;script&gt;"')
        self.assertNotContains(response, "GitHub: \"ani\" <script>")
        self.assertContains(
            response,
            'data-deskripsi="Baris pertama\nBaris &quot;kedua&quot; &lt;b&gt;x&lt;/b&gt;"',
        )
        self.assertNotContains(response, "<b>x</b>")


class JurusanPaginationTests(BaseTest):
    def setUp(self):
        super().setUp()
        for index in range(6):
            Jurusan.objects.create(
                nama=f"Prodi Uji {index + 1}", kode_jurusan=f"PU{index + 1}"
            )

    def test_home_renders_first_jurusan_page_with_links(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-jurusan-pagination")
        self.assertContains(response, "js/jurusan-pagination.js")
        html = response.content.decode()
        self.assertEqual(html.count('class="jurusan-card'), 4)
        self.assertContains(response, 'href="?jurusan_page=2#jurusan"')
        self.assertContains(response, "Halaman 1 dari 2")
        self.assertContains(response, "Lihat Selanjutnya")

    def test_second_page_renders_remaining_jurusan(self):
        response = self.client.get(reverse("home"), {"jurusan_page": 2})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["jurusan_page_obj"].number, 2)
        html = response.content.decode()
        self.assertEqual(html.count('class="jurusan-card'), 2)
        self.assertContains(response, "Kembali ke Awal")
        self.assertContains(response, 'href="?jurusan_page=1#jurusan"')

    def test_fetch_request_returns_jurusan_partial_only(self):
        response = self.client.get(
            reverse("home"), {"jurusan_page": 2}, HTTP_X_REQUESTED_WITH="fetch"
        )

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertNotIn("<!DOCTYPE html>", html)
        self.assertNotIn('id="main-navbar"', html)
        self.assertEqual(html.count('class="jurusan-card'), 2)
        self.assertIn("Prodi Uji 5", html)
        self.assertIn("Prodi Uji 6", html)
        self.assertNotIn("Prodi Uji 1", html)
        self.assertIn("Halaman 2 dari 2", html)
        self.assertIn("Kembali ke Awal", html)
        self.assertIn('href="?jurusan_page=1#jurusan"', html)
        vary = {item.strip() for item in response["Vary"].split(",")}
        self.assertEqual(vary, {"X-Requested-With", "Accept-Encoding"})

    def test_fetch_partial_uses_cached_home_context(self):
        self.client.get(reverse("home"))
        response = self.client.get(
            reverse("home"), {"jurusan_page": 2}, HTTP_X_REQUESTED_WITH="fetch"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Prodi Uji 6", response.content.decode())

    def test_other_requested_with_header_still_returns_full_page(self):
        response = self.client.get(
            reverse("home"), {"jurusan_page": 2}, HTTP_X_REQUESTED_WITH="XMLHttpRequest"
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="main-navbar"')
        self.assertEqual(response.content.decode().count('class="jurusan-card'), 2)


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

    def test_cta_section_valid_only_for_beranda(self):
        beranda = GaleriFoto(halaman=GaleriFoto.Halaman.BERANDA, section=GaleriFoto.Section.CTA)
        beranda.clean()

        jurusan = GaleriFoto(
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.CTA,
            jurusan=Jurusan.objects.create(nama="RPL", kode_jurusan="RPL"),
        )
        with self.assertRaises(ValidationError) as raised:
            jurusan.clean()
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


class UrutanOtomatisTests(TestCase):
    def test_field_urutan_hanya_tersisa_di_layanan_dan_anggota(self):
        for model in (GaleriFoto, Kelas, StrukturSekolah):
            with self.subTest(model=model.__name__):
                self.assertNotIn("urutan", [f.name for f in model._meta.get_fields()])
        for model in (Layanan, AnggotaTimRedaksi):
            with self.subTest(model=model.__name__):
                self.assertIn("urutan", [f.name for f in model._meta.get_fields()])

    def test_meta_ordering_otomatis(self):
        self.assertEqual(GaleriFoto._meta.ordering, ["halaman", "section", "id"])
        self.assertEqual(Kelas._meta.ordering, ("tingkat", "nama", "id"))
        self.assertEqual(StrukturSekolah._meta.ordering, ["id"])

    def test_foto_talent_menyimpan_section_eksplisit(self):
        talent = FotoTalent.objects.create(
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.CTA,
            foto="galeri/talent.png",
        )
        talent.refresh_from_db()
        self.assertEqual(talent.section, GaleriFoto.Section.CTA)

    def test_urutan_query_kelas_memakai_tingkat_nama_id(self):
        jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        for nama, tingkat in (("XII B", "XII"), ("X B", "X"), ("X A", "X")):
            Kelas.objects.create(nama=nama, tingkat=tingkat, jurusan=jurusan)

        self.assertEqual(
            list(Kelas.objects.values_list("nama", flat=True)),
            ["X A", "X B", "XII B"],
        )

    def test_urutan_query_galeri_foto_memakai_halaman_section_id(self):
        hero_pertama = GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
        )
        hero_kedua = GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
        )
        cta = GaleriFoto.objects.create(
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.CTA,
        )

        self.assertEqual(
            list(GaleriFoto.objects.values_list("pk", flat=True)),
            [cta.pk, hero_pertama.pk, hero_kedua.pk],
        )


class GaleriFotoAdminTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        self.kegiatan_jurusan = GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.KEGIATAN,
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.GALERI,
            jurusan=self.jurusan,
            caption="Kegiatan Jurusan",
        )
        self.talent_jurusan = GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.CUTOUT,
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.HERO,
            jurusan=self.jurusan,
            caption="Talent Jurusan",
        )
        self.kegiatan_beranda = GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.KEGIATAN,
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
            caption="Kegiatan Beranda",
        )
        self.talent_beranda = GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.CUTOUT,
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
            caption="Talent Beranda",
        )
        self.superuser = User.objects.create_superuser(
            "admin-foto", "admin-foto@example.com", "pass"
        )

    def test_inlines_scope_to_jurusan_and_photo_type(self):
        request = RequestFactory().get("/superlog/")
        request.user = self.superuser

        kegiatan_inline = FotoKegiatanInline(Jurusan, admin.site)
        talent_inline = FotoTalentInline(Jurusan, admin.site)

        self.assertEqual(
            list(kegiatan_inline.get_queryset(request)),
            [self.kegiatan_jurusan],
        )
        self.assertEqual(
            list(talent_inline.get_queryset(request)),
            [self.talent_jurusan],
        )
        self.assertEqual(
            list(kegiatan_inline.get_formset(request).form.base_fields),
            ["foto", "caption"],
        )
        self.assertEqual(
            list(talent_inline.get_formset(request).form.base_fields),
            ["foto", "caption"],
        )

    def test_separate_admin_lists_and_forms_hide_jenis(self):
        self.client.force_login(self.superuser)
        kegiatan_list = self.client.get(
            reverse("admin:otak_aplikasi_fotokegiatan_changelist")
        )
        talent_list = self.client.get(
            reverse("admin:otak_aplikasi_fototalent_changelist")
        )

        self.assertEqual(kegiatan_list.status_code, 200)
        self.assertEqual(talent_list.status_code, 200)
        self.assertContains(kegiatan_list, "Kegiatan Jurusan")
        self.assertNotContains(kegiatan_list, "Talent Jurusan")
        self.assertContains(talent_list, "Talent Jurusan")
        self.assertNotContains(talent_list, "Kegiatan Jurusan")

        for url_name in (
            "admin:otak_aplikasi_fotokegiatan_add",
            "admin:otak_aplikasi_fototalent_add",
        ):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'name="jenis"')

        kegiatan_add = self.client.get(reverse("admin:otak_aplikasi_fotokegiatan_add"))
        talent_add = self.client.get(reverse("admin:otak_aplikasi_fototalent_add"))
        for response in (kegiatan_add, talent_add):
            self.assertContains(response, 'name="section"')
            self.assertNotContains(response, 'name="urutan"')
        talent_admin = admin.site._registry[FotoTalent]
        self.assertIn("section", talent_admin.fields)
        self.assertIn("section", talent_admin.list_display)
        self.assertIn("section", talent_admin.list_filter)
        self.assertNotIn("urutan", talent_admin.fields)
        self.assertNotIn("urutan", talent_admin.list_display)
        self.assertNotIn("urutan", talent_admin.list_filter)

    def test_talent_admin_uses_explicit_section(self):
        self.client.force_login(self.superuser)

        hero_response = self.client.post(
            reverse("admin:otak_aplikasi_fototalent_add"),
            {
                "foto": SimpleUploadedFile(
                    "talent-hero.png", rgba_png_bytes(), content_type="image/png"
                ),
                "caption": "Talent Hero",
                "halaman": GaleriFoto.Halaman.BERANDA,
                "section": GaleriFoto.Section.HERO,
                "jurusan": "",
            },
        )
        cta_response = self.client.post(
            reverse("admin:otak_aplikasi_fototalent_add"),
            {
                "foto": SimpleUploadedFile(
                    "talent-cta.png", rgba_png_bytes(), content_type="image/png"
                ),
                "caption": "Talent CTA",
                "halaman": GaleriFoto.Halaman.BERANDA,
                "section": GaleriFoto.Section.CTA,
                "jurusan": "",
            },
        )

        self.assertEqual(hero_response.status_code, 302)
        self.assertEqual(cta_response.status_code, 302)
        self.assertEqual(
            GaleriFoto.objects.get(caption="Talent Hero").section,
            GaleriFoto.Section.HERO,
        )
        self.assertEqual(
            GaleriFoto.objects.get(caption="Talent CTA").section,
            GaleriFoto.Section.CTA,
        )

        jumlah_sebelum = GaleriFoto.objects.count()
        invalid_response = self.client.post(
            reverse("admin:otak_aplikasi_fototalent_add"),
            {
                "foto": SimpleUploadedFile(
                    "talent-invalid.png", rgba_png_bytes(), content_type="image/png"
                ),
                "caption": "Talent Invalid",
                "halaman": GaleriFoto.Halaman.BERANDA,
                "section": GaleriFoto.Section.GALERI,
                "jurusan": "",
            },
        )

        self.assertEqual(invalid_response.status_code, 200)
        self.assertContains(
            invalid_response, "Section tidak tersedia untuk halaman ini."
        )
        self.assertEqual(GaleriFoto.objects.count(), jumlah_sebelum)
        self.assertFalse(
            GaleriFoto.objects.filter(caption="Talent Invalid").exists()
        )

    def test_inline_forms_fix_halaman_section_and_jenis(self):
        kegiatan_form = FotoKegiatanInlineForm(
            data={"caption": "Kegiatan Inline"},
            files={
                "foto": SimpleUploadedFile(
                    "kegiatan-inline.png", png_bytes(), content_type="image/png"
                )
            },
            instance=FotoKegiatan(jurusan=self.jurusan),
        )
        talent_form = FotoTalentInlineForm(
            data={"caption": "Talent Inline"},
            files={
                "foto": SimpleUploadedFile(
                    "talent-inline.png", rgba_png_bytes(), content_type="image/png"
                )
            },
            instance=FotoTalent(jurusan=self.jurusan),
        )

        self.assertTrue(kegiatan_form.is_valid(), kegiatan_form.errors)
        self.assertTrue(talent_form.is_valid(), talent_form.errors)
        kegiatan = kegiatan_form.save()
        talent = talent_form.save()

        self.assertEqual(kegiatan.halaman, GaleriFoto.Halaman.JURUSAN)
        self.assertEqual(kegiatan.section, GaleriFoto.Section.GALERI)
        self.assertEqual(kegiatan.jenis, GaleriFoto.Jenis.KEGIATAN)
        self.assertEqual(kegiatan.jurusan, self.jurusan)
        self.assertEqual(talent.halaman, GaleriFoto.Halaman.JURUSAN)
        self.assertEqual(talent.section, GaleriFoto.Section.HERO)
        self.assertEqual(talent.jenis, GaleriFoto.Jenis.CUTOUT)
        self.assertEqual(talent.jurusan, self.jurusan)

    def test_jurusan_change_page_splits_kegiatan_and_talent_inlines(self):
        self.client.force_login(self.superuser)
        response = self.client.get(
            reverse("admin:otak_aplikasi_jurusan_change", args=[self.jurusan.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Foto kegiatan")
        self.assertContains(response, "Foto talent")
        self.assertContains(response, "Kegiatan Jurusan")
        self.assertContains(response, "Talent Jurusan")

    def test_add_forms_force_matching_jenis(self):
        self.client.force_login(self.superuser)
        kegiatan_response = self.client.post(
            reverse("admin:otak_aplikasi_fotokegiatan_add"),
            {
                "foto": SimpleUploadedFile(
                    "kegiatan.png", png_bytes(), content_type="image/png"
                ),
                "caption": "Kegiatan Baru",
                "halaman": GaleriFoto.Halaman.BERANDA,
                "section": GaleriFoto.Section.HERO,
                "jurusan": "",
            },
        )
        talent_response = self.client.post(
            reverse("admin:otak_aplikasi_fototalent_add"),
            {
                "foto": SimpleUploadedFile(
                    "talent.png", rgba_png_bytes(), content_type="image/png"
                ),
                "caption": "Talent Baru",
                "halaman": GaleriFoto.Halaman.BERANDA,
                "section": GaleriFoto.Section.HERO,
                "jurusan": "",
            },
        )

        self.assertEqual(kegiatan_response.status_code, 302)
        self.assertEqual(talent_response.status_code, 302)
        self.assertEqual(
            GaleriFoto.objects.get(caption="Kegiatan Baru").jenis,
            GaleriFoto.Jenis.KEGIATAN,
        )
        self.assertEqual(
            GaleriFoto.objects.get(caption="Talent Baru").jenis,
            GaleriFoto.Jenis.CUTOUT,
        )

    def test_talent_form_rejects_non_png(self):
        self.client.force_login(self.superuser)
        response = self.client.post(
            reverse("admin:otak_aplikasi_fototalent_add"),
            {
                "foto": SimpleUploadedFile(
                    "talent.jpg", png_bytes(), content_type="image/jpeg"
                ),
                "caption": "Talent Salah Format",
                "halaman": GaleriFoto.Halaman.BERANDA,
                "section": GaleriFoto.Section.HERO,
                "jurusan": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            GaleriFoto.objects.filter(caption="Talent Salah Format").exists()
        )
        self.assertContains(response, "Cutout harus PNG atau WebP transparan")


class GaleriFotoSignalTests(BaseTest):
    def test_save_and_delete_clear_cache(self):
        cache.set("galeri_probe", "x")
        foto = GaleriFoto.objects.create(halaman=GaleriFoto.Halaman.BERANDA, section=GaleriFoto.Section.HERO)
        self.assertIsNone(cache.get("galeri_probe"))

        cache.set("galeri_probe", "x")
        foto.delete()
        self.assertIsNone(cache.get("galeri_probe"))

    def test_proxy_save_sets_jenis_and_clears_cache(self):
        cache.set("galeri_probe", "x")
        kegiatan = FotoKegiatan.objects.create(
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
        )
        self.assertEqual(kegiatan.jenis, GaleriFoto.Jenis.KEGIATAN)
        self.assertIsNone(cache.get("galeri_probe"))

        cache.set("galeri_probe", "x")
        talent = FotoTalent.objects.create(
            halaman=GaleriFoto.Halaman.BERANDA,
            section=GaleriFoto.Section.HERO,
        )
        self.assertEqual(talent.jenis, GaleriFoto.Jenis.CUTOUT)
        self.assertEqual(list(FotoTalent.objects.all()), [talent])
        self.assertEqual(list(FotoKegiatan.objects.all()), [kegiatan])
        self.assertIsNone(cache.get("galeri_probe"))


class HomeViewTests(BaseTest):
    def test_home_context_uses_beranda_photos(self):
        for _ in range(3):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.BERANDA,
                section=GaleriFoto.Section.HERO,
            )
        for _ in range(2):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.BERANDA,
                section=GaleriFoto.Section.SAMBUTAN,
            )
        for _ in range(3):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.BERANDA,
                section=GaleriFoto.Section.FILOSOFI,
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

    def test_pusat_keunggulan_cards_link_to_jurusan_detail(self):
        jurusan_a = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        jurusan_b = Jurusan.objects.create(nama="Teknik Komputer Jaringan", kode_jurusan="TKJ")

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('class="jurusan-mosaic', html)
        self.assertIn("jurusan-card-body", html)
        self.assertIn("Lihat Detail Program", html)
        for jurusan in (jurusan_a, jurusan_b):
            with self.subTest(jurusan=jurusan.nama):
                url = reverse("program_studi_detail", args=[jurusan.slug])
                self.assertIn(f'href="{url}"', html)
                self.assertIn(jurusan.nama, html)
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_home_omits_summary_navigation_below_partner_marquee(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertNotIn("Navigasi ringkasan beranda", html)
        self.assertNotIn("hub-nav-scroll", html)

    def test_home_summary_hub_uses_page_data_and_links(self):
        jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        for index in range(5):
            FasilitasLab.objects.create(
                jurusan=jurusan,
                nama_lab=f"Lab Uji {index}",
                deskripsi=f"Deskripsi laboratorium {index}",
            )
        ekskul_category = ektraCategory.objects.create(name="Teknologi")
        ekskul = ektra.objects.create(
            title="Pramuka Uji",
            pembina="Kak Uji",
            lokasi="Lapangan Sekolah",
            content="Kegiatan wajib pembentukan karakter.",
            jadwal="13.00 - 15.00",
            hari="Jumat",
            type_ektra="Wajib",
            tahun=2026,
            category=ekskul_category,
        )
        ektra.objects.create(
            title="Robotik Uji",
            pembina="Kak Uji",
            lokasi="Lab Komputer",
            content="Kegiatan pilihan pengembangan teknologi.",
            jadwal="15.00 - 17.00",
            hari="Sabtu",
            type_ektra="Pilihan",
            tahun=2026,
            category=ekskul_category,
        )
        IdentitasSekolah.objects.all().delete()
        IdentitasSekolah.objects.create(
            nama="SMK Nurul Jadid Uji",
            status_akreditasi="A",
            tahun_berdiri="1999",
            npsn="12345678",
            alamat="Jl. Uji No. 1",
        )
        kepala = StaffDanGuru.objects.create(
            nama="Kepala Uji",
            jabatan="Kepala Sekolah",
            deskripsi="",
            pendidikan="S1",
        )
        make_node(kepala)
        pengumuman_category = categoryPengumuman.objects.create(nama="Umum")
        penting = Pengumuman.objects.create(
            judul="Penting Uji",
            category=pengumuman_category,
            penting=True,
        )
        Pengumuman.objects.create(
            judul="Biasa Uji",
            category=pengumuman_category,
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        for section_id in (
            "profil-sekolah",
            "fasilitas",
            "jurusan",
            "ekstrakurikuler",
            "pengumuman",
            "berita",
            "kontak",
        ):
            with self.subTest(section=section_id):
                self.assertIn(f'id="{section_id}"', html)

        self.assertEqual(len(response.context["fasilitas_lab_list"]), 4)
        self.assertEqual(response.context["fasilitas_lab_total"], 5)
        self.assertEqual(len(response.context["ektra_preview"]), 2)
        self.assertEqual(response.context["ektra_total"], 2)
        self.assertEqual(response.context["ektra_wajib_total"], 1)
        self.assertEqual(response.context["ektra_pilihan_total"], 1)
        self.assertEqual(response.context["guru_total"], 1)
        self.assertEqual(response.context["struktur_total"], 1)
        self.assertEqual(response.context["pengumuman_penting"], penting)
        self.assertEqual(
            [item.judul for item in response.context["pengumuman_preview"]],
            ["Biasa Uji"],
        )

        self.assertContains(response, "Lab Uji 0")
        self.assertNotContains(response, "Lab Uji 4")
        self.assertContains(response, "Pramuka Uji")
        self.assertContains(response, "Robotik Uji")
        self.assertContains(response, "Penting Uji")
        self.assertContains(response, "Biasa Uji")
        self.assertContains(response, "SMK Nurul Jadid Uji")
        self.assertContains(response, "Jl. Uji No. 1")
        for url_name in (
            "facilities",
            "extracurricular",
            "announcements",
            "profile",
            "struktur_sekolah",
            "program_studi",
            "berita",
            "kontak",
        ):
            with self.subTest(link=url_name):
                self.assertContains(response, f'href="{reverse(url_name)}"')
        self.assertContains(
            response,
            f'href="{reverse("extracurricular_detail", args=[ekskul.slug])}"',
        )
        self.assertContains(
            response,
            f'href="{reverse("announcements_detail", args=[penting.slug])}"',
        )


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
        self.assertIn(b'data-cutout="besar"', response.content)
        self.assertIn(b'data-cutout-varian="hero"', response.content)
        self.assertIn(b"drop-shadow-[0_28px_38px_rgba(15,23,42,0.24)]", response.content)
        self.assertIn(b"w-[46%]", response.content)
        self.assertNotIn(b"border-4 border-surface shadow-sm", response.content)

    def test_beranda_cta_renders_large_supporting_cutouts(self):
        for index in range(3):
            GaleriFoto.objects.create(
                jenis=GaleriFoto.Jenis.CUTOUT,
                halaman=GaleriFoto.Halaman.BERANDA,
                section=GaleriFoto.Section.CTA,
                caption=f"Talent CTA {index}",
                foto=SimpleUploadedFile(f"cta-{index}.png", rgba_png_bytes(), content_type="image/png"),
            )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        cta = response.context["foto_beranda"]["cta"]
        self.assertEqual([foto.caption for foto in cta], ["Talent CTA 0", "Talent CTA 1"])
        html = response.content.decode()
        self.assertIn('data-cta-cutout="kiri"', html)
        self.assertIn('data-cta-cutout="kanan"', html)
        self.assertIn("hidden lg:block", html)
        self.assertIn("w-[180px]", html)
        self.assertIn('data-cutout-varian="kiri"', html)
        self.assertIn('data-cutout-varian="kanan"', html)
        self.assertIn("drop-shadow-[-10px_26px_32px_rgba(0,105,122,0.25)]", html)
        self.assertIn("drop-shadow-[10px_26px_32px_rgba(0,71,171,0.25)]", html)
        self.assertNotIn("Talent CTA 2", html)
        self.assertEqual(html.count('data-cutout="besar"'), 2)

    def test_beranda_cta_omits_cutouts_when_empty(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"data-cta-cutout=", response.content)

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


class ProgramStudiIndexTests(BaseTest):
    def test_program_studi_dudi_marquee_matches_home(self):
        jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        jurusan_lain = Jurusan.objects.create(nama="Teknik Komputer Jaringan", kode_jurusan="TKJ")
        MitraIndustri.objects.create(jurusan=jurusan, nama="PT Satu")
        MitraIndustri.objects.create(jurusan=jurusan_lain, nama="PT Satu")
        MitraIndustri.objects.create(
            jurusan=jurusan,
            nama="PT Dua",
            logo=SimpleUploadedFile("mitra.png", png_bytes(), content_type="image/png"),
        )

        home = self.client.get("/")
        prodi = self.client.get("/program-studi/")

        self.assertEqual(home.status_code, 200)
        self.assertEqual(prodi.status_code, 200)
        self.assertEqual(prodi.context["mitra_original_count"], 2)
        self.assertEqual(len(prodi.context["mitra_marquee_items"]), 12)
        self.assertEqual(prodi.context["mitra_duration"], 36)

        home_html = home.content.decode()
        prodi_html = prodi.content.decode()
        item_class = "mr-8 flex h-20 w-36 shrink-0 flex-col items-center justify-center gap-1.5"
        for html in (home_html, prodi_html):
            self.assertIn('class="dudi-viewport w-full overflow-hidden"', html)
            self.assertIn('id="dudi-slider-track"', html)
            self.assertIn('class="dudi-track flex w-max gap-y-3"', html)
            self.assertIn('style="animation-duration: 36s"', html)
            self.assertIn('class="max-h-10 max-w-[6rem] object-contain"', html)
            self.assertEqual(html.count(item_class), 24)
            self.assertNotIn("mitra-logo", html)
        self.assertIn("animation: dudi-marquee", prodi_html)
        self.assertIn("class=\"dudi-duplicate flex\"", prodi_html)

    def test_program_studi_index_shows_kegiatan_photos_per_jurusan(self):
        jurusan_a = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        jurusan_b = Jurusan.objects.create(nama="Teknik Komputer Jaringan", kode_jurusan="TKJ")
        for caption in ("Kegiatan RPL 1", "Kegiatan RPL 2"):
            GaleriFoto.objects.create(
                jenis=GaleriFoto.Jenis.KEGIATAN,
                halaman=GaleriFoto.Halaman.JURUSAN,
                section=GaleriFoto.Section.GALERI,
                jurusan=jurusan_a,
                caption=caption,
                foto=SimpleUploadedFile(f"{caption}.png", png_bytes(), content_type="image/png"),
            )
        GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.KEGIATAN,
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.GALERI,
            jurusan=jurusan_b,
            caption="Kegiatan TKJ 1",
            foto=SimpleUploadedFile("kegiatan-tkj.png", png_bytes(), content_type="image/png"),
        )
        GaleriFoto.objects.create(
            jenis=GaleriFoto.Jenis.CUTOUT,
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.HERO,
            jurusan=jurusan_a,
            caption="Talent RPL",
            foto=SimpleUploadedFile("talent-rpl.png", rgba_png_bytes(), content_type="image/png"),
        )

        response = self.client.get("/program-studi/")

        self.assertEqual(response.status_code, 200)
        by_slug = {j.slug: j for j in response.context["jurusan_list"]}
        self.assertEqual(
            [foto.caption for foto in by_slug[jurusan_a.slug].foto_kegiatan_list],
            ["Kegiatan RPL 1", "Kegiatan RPL 2"],
        )
        self.assertEqual(
            [foto.caption for foto in by_slug[jurusan_b.slug].foto_kegiatan_list],
            ["Kegiatan TKJ 1"],
        )
        html = response.content.decode()
        self.assertIn("Galeri Kegiatan", html)
        self.assertIn("Kegiatan RPL 1", html)
        self.assertIn("Kegiatan RPL 2", html)
        self.assertIn("Kegiatan TKJ 1", html)
        self.assertNotIn("Talent RPL", html)

    def test_dudi_logo_and_icon_link_to_mitra_website(self):
        jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        MitraIndustri.objects.create(
            jurusan=jurusan,
            nama="PT Logo",
            website="https://logo.example.com/profil",
            logo=SimpleUploadedFile("logo-mitra.png", png_bytes(), content_type="image/png"),
        )
        MitraIndustri.objects.create(
            jurusan=jurusan,
            nama="CV Kontak",
            website="https://wa.me/6281234567890",
        )
        MitraIndustri.objects.create(jurusan=jurusan, nama="Tanpa Link")

        for path in ("/", "/program-studi/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                html = response.content.decode()

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'href="https://logo.example.com/profil"')
                self.assertContains(response, 'href="https://wa.me/6281234567890"')
                self.assertContains(response, 'target="_blank"')
                self.assertContains(response, 'rel="noopener noreferrer"')
                self.assertRegex(
                    html,
                    r'<a[^>]+href="https://logo\.example\.com/profil"[^>]*>\s*'
                    r'<img[^>]+alt="PT Logo"',
                )
                self.assertRegex(
                    html,
                    r'<a[^>]+href="https://wa\.me/6281234567890"[^>]*>\s*'
                    r'<span class="material-symbols-outlined[^"]*"[^>]*>apartment</span>',
                )
                self.assertNotContains(response, "Buka situs Tanpa Link")


class ProgramStudiDetailTests(BaseTest):
    def test_jurusan_detail_renders_kaprodi_from_staff(self):
        guru = StaffDanGuru.objects.create(
            nama="Kaprodi Uji",
            jabatan="Ketua Program Keahlian RPL",
            email="kaprodi@example.com",
            deskripsi="",
            pendidikan="S1",
        )
        self.jurusan.kaprodi = guru
        self.jurusan.save()

        response = self.client.get(
            reverse("program_studi_detail", args=[self.jurusan.slug])
        )

        self.assertContains(response, "Kaprodi Uji")
        self.assertContains(response, "kaprodi@example.com")

    def test_jurusan_detail_shows_fallback_without_kaprodi(self):
        response = self.client.get(
            reverse("program_studi_detail", args=[self.jurusan.slug])
        )

        self.assertContains(response, "Belum ditentukan")

    def setUp(self):
        super().setUp()
        self.jurusan = Jurusan.objects.create(nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL")
        self.jurusan_lain = Jurusan.objects.create(nama="Teknik Komputer Jaringan", kode_jurusan="TKJ")

        for index in range(2):
            GaleriFoto.objects.create(
                jenis=GaleriFoto.Jenis.CUTOUT,
                halaman=GaleriFoto.Halaman.JURUSAN,
                section=GaleriFoto.Section.HERO,
                jurusan=self.jurusan,
                foto=SimpleUploadedFile(f"hero-{index}.png", rgba_png_bytes(), content_type="image/png"),
            )
        for index in range(3):
            GaleriFoto.objects.create(
                halaman=GaleriFoto.Halaman.JURUSAN,
                section=GaleriFoto.Section.GALERI,
                jurusan=self.jurusan,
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
        html = response.content.decode()
        self.assertNotIn("grid grid-cols-2 gap-3 mt-4", html)
        self.assertNotIn("w-[44%] max-w-[240px]", html)
        self.assertEqual(html.count('data-cutout-varian="detail-1"'), 1)
        self.assertEqual(html.count('data-cutout-varian="detail-2"'), 1)
        self.assertIn("drop-shadow-[0_26px_30px_rgba(0,71,171,0.24)]", html)
        self.assertIn("drop-shadow-[0_26px_30px_rgba(0,105,122,0.24)]", html)
        self.assertNotIn('id="talent-jurusan-1"', html)
        self.assertNotIn('id="talent-jurusan-2"', html)
        self.assertNotIn("Talent RPL", html)
        profile_start = html.index('id="profil-jurusan"')
        profile_heading = html.index('id="profil-jurusan-heading"')
        cutout_1 = html.index('data-cutout-varian="detail-1"')
        cutout_2 = html.index('data-cutout-varian="detail-2"')
        profile_end = html.index('id="kurikulum"')
        alumni_heading = html.index('id="alumni-jurusan-heading"')
        self.assertLess(profile_start, profile_heading)
        self.assertLess(profile_heading, cutout_1)
        self.assertLess(cutout_1, profile_end)
        self.assertLess(profile_end, alumni_heading)
        self.assertLess(alumni_heading, cutout_2)

        foto_jurusan = response.context["foto_jurusan"]
        self.assertEqual(len(foto_jurusan["hero"]), 2)
        self.assertEqual(len(foto_jurusan["galeri"]), 3)
        self.assertTrue(all(foto.jurusan_id == self.jurusan.id for foto in foto_jurusan["galeri"]))
        self.assertTrue(all(foto.section == "galeri" for foto in foto_jurusan["galeri"]))

        guru_produktif = list(response.context["guru_produktif"])
        self.assertEqual({guru.id for guru in guru_produktif}, {self.guru_a.id, self.guru_b.id})

    def test_detail_renders_single_hero_cutout_inside_profile_section(self):
        GaleriFoto.objects.filter(jurusan=self.jurusan, section=GaleriFoto.Section.HERO).last().delete()

        response = self.client.get(f"/program-studi/{self.jurusan.slug}/")

        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertNotIn('id="talent-jurusan-1"', html)
        self.assertNotIn('id="talent-jurusan-2"', html)
        self.assertEqual(html.count('data-cutout-varian="detail-1"'), 1)
        self.assertNotIn('data-cutout-varian="detail-2"', html)
        self.assertLess(
            html.index('id="profil-jurusan"'),
            html.index('data-cutout-varian="detail-1"'),
        )
        self.assertLess(
            html.index('data-cutout-varian="detail-1"'),
            html.index('id="kurikulum"'),
        )
        alumni_heading = html.index('id="alumni-jurusan-heading"')
        self.assertNotIn(
            'data-cutout',
            html[alumni_heading:html.index('id="kaprodi-detail-heading"')],
        )

    def test_detail_shows_empty_state_without_fotos_and_teachers(self):
        kosong = Jurusan.objects.create(nama="Jurusan Kosong", kode_jurusan="KOSONG")

        response = self.client.get(f"/program-studi/{kosong.slug}/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Foto kegiatan belum tersedia.")
        self.assertContains(response, "Data guru pengajar belum tersedia.")
        self.assertNotIn('data-cutout="besar"', response.content.decode())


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

    def make_node(self, guru, induk=None, aktif=True):
        return StrukturSekolah.objects.create(
            guru=guru, induk=induk, aktif=aktif
        )

    def test_renders_only_active_nodes_under_parent(self):
        root = self.make_node(self.make_guru("Kepala Uji", "Kepala Sekolah"))
        self.make_node(
            self.make_guru("Waka Lama", "Wakil Kepala Sekolah"),
            induk=root,
            aktif=False,
        )
        self.make_node(
            self.make_guru("Waka Baru", "Wakil Kepala Sekolah"),
            induk=root,
        )

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(response.status_code, 200)
        children = response.context["roots"][0].children
        self.assertEqual([node.nama_tampil for node in children], ["Waka Baru"])
        self.assertNotContains(response, "Waka Lama")

    def test_node_baru_tidak_memerlukan_field_urutan(self):
        self.assertNotIn(
            "urutan", [field.name for field in StrukturSekolah._meta.get_fields()]
        )
        node = self.make_node(self.make_guru("Kepala Baru", "Kepala Sekolah"))
        node.refresh_from_db()
        self.assertEqual(node.nama_tampil, "Kepala Baru")

    def test_children_follow_canonical_jabatan_order(self):
        root = self.make_node(self.make_guru("Kepala Sekolah", "Kepala Sekolah"))
        self.make_node(
            self.make_guru(
                "Waka Kurikulum", "Wakil Kepala Sekolah Bidang Kurikulum"
            ),
            induk=root,
        )
        self.make_node(
            self.make_guru("Waka HUBIN", "Wakil Kepala Sekolah Bidang HUBIN"),
            induk=root,
        )

        response = self.client.get("/struktur-sekolah/")

        children = response.context["roots"][0].children
        self.assertEqual(
            [node.nama_tampil for node in children],
            ["Waka HUBIN", "Waka Kurikulum"],
        )

    def test_kaprodi_follow_jurusan_order(self):
        guru_rpl = self.make_guru("Kaprodi RPL", "Guru Mata Pelajaran")
        guru_tkj = self.make_guru("Kaprodi TKJ", "Guru Mata Pelajaran")
        Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            kaprodi=guru_rpl,
        )
        Jurusan.objects.create(
            nama="Teknik Komputer dan Jaringan",
            kode_jurusan="TKJ",
            kaprodi=guru_tkj,
        )

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(
            [node.nama_tampil for node in response.context["kaprodi"]],
            ["Kaprodi RPL", "Kaprodi TKJ"],
        )

    def test_kaprodi_listed_outside_pimpinan_tree(self):
        root = self.make_node(self.make_guru("Kepala Uji", "Kepala Sekolah"))
        waka = self.make_node(
            self.make_guru(
                "Waka Akademik", "Wakil Kepala Sekolah Bidang Akademik"
            ),
            induk=root,
        )
        kaprodi_guru = self.make_guru(
            "Kaprodi Uji", "Ketua Program Keahlian RPL"
        )
        self.make_node(kaprodi_guru, induk=waka)
        Jurusan.objects.create(
            nama="RPL Uji", kode_jurusan="RPL", kaprodi=kaprodi_guru
        )

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(
            [node.nama_tampil for node in response.context["kaprodi"]],
            ["Kaprodi Uji"],
        )
        self.assertContains(response, "Kaprodi Uji")

    def test_cycle_is_not_rendered_and_page_still_responds(self):
        first = self.make_node(
            self.make_guru("Node A", "Kepala Sekolah")
        )
        second = self.make_node(
            self.make_guru(
                "Node B", "Wakil Kepala Sekolah Bidang Kurikulum"
            )
        )
        StrukturSekolah.objects.filter(pk=first.pk).update(induk=second)
        StrukturSekolah.objects.filter(pk=second.pk).update(induk=first)

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["roots"], [])
        self.assertContains(response, "Struktur belum diatur")

    def test_linked_guru_exposes_modal_data(self):
        guru = self.make_guru("Guru Uji", "Kepala Sekolah")
        self.make_node(guru)

        response = self.client.get("/struktur-sekolah/")

        self.assertContains(response, "data-struktur-trigger")
        self.assertContains(response, 'data-nama="Guru Uji"')
        self.assertContains(response, 'data-deskripsi="Bio singkat"')
        self.assertContains(response, 'id="struktur-modal"')

    def test_groups_kaprodi_teachers_and_tata_usaha(self):
        from otak_aplikasi.models import Jurusan, MataPelajaran

        jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak Uji", kode_jurusan="RPLUJI"
        )
        mapel = MataPelajaran.objects.create(nama="Pemrograman Uji")
        root = self.make_node(self.make_guru("Kepala Uji", "Kepala Sekolah"))
        waka = self.make_node(
            self.make_guru(
                "Waka Kurikulum Uji",
                "Wakil Kepala Sekolah Bidang Kurikulum",
            ),
            induk=root,
        )
        kaprodi_guru = self.make_guru(
            "Kaprodi Uji", "Ketua Program Keahlian RPLUJI"
        )
        kaprodi_guru.jurusan.add(jurusan)
        jurusan.kaprodi = kaprodi_guru
        jurusan.save()
        self.make_node(kaprodi_guru, induk=waka)
        guru = self.make_guru("Guru Uji", "Guru Mata Pelajaran")
        guru.jurusan.add(jurusan)
        guru.mata_pelajaran.add(mapel)
        tu = self.make_node(
            self.make_guru("Kepala TU Uji", "Kepala Tata Usaha"),
            induk=root,
        )
        staff = self.make_node(
            self.make_guru("Staf TU Uji", "Staf Tata Usaha"),
            induk=tu,
        )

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

        self.make_node(self.make_guru("Kepala Uji", "Kepala Sekolah"))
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
        node = self.make_node(self.make_guru("Kepala Uji", "Kepala Sekolah"))
        node.induk = node

        with self.assertRaises(ValidationError):
            node.clean()

    def test_foto_src_falls_back_to_guru_image(self):
        guru = self.make_guru("Guru Uji", "Kepala Sekolah")
        guru.image.save("guru.png", ContentFile(png_bytes()), save=True)
        node = self.make_node(guru)

        self.assertEqual(node.foto_src, guru.image.url)

    def test_struktur_page_kaprodi_comes_from_jurusan_kaprodi(self):
        self.make_node(self.make_guru("Kepala Uji", "Kepala Sekolah"))
        guru = self.make_guru("Kaprodi Uji", "Guru Mata Pelajaran")
        Jurusan.objects.create(
            nama="Jurusan Kaprodi Uji", kode_jurusan="KPU", kaprodi=guru
        )

        response = self.client.get(reverse("struktur_sekolah"))

        self.assertEqual(response.context["kaprodi"][0].guru, guru)
        self.assertEqual(response.context["stats"]["program"], 1)
        self.assertContains(response, "data-struktur-trigger")

    def test_jurusan_without_kaprodi_not_in_units(self):
        self.make_node(self.make_guru("Kepala Uji", "Kepala Sekolah"))
        guru = self.make_guru("Kaprodi Uji", "Guru Mata Pelajaran")
        dengan = Jurusan.objects.create(
            nama="Jurusan Ber-Kaprodi", kode_jurusan="BK", kaprodi=guru
        )
        Jurusan.objects.create(
            nama="Jurusan Tanpa Kaprodi", kode_jurusan="TK"
        )

        response = self.client.get(reverse("struktur_sekolah"))

        self.assertEqual(
            [unit["jurusan"] for unit in response.context["jurusan_units"]],
            [dengan],
        )
        self.assertEqual(response.context["stats"]["program"], 1)

    def test_two_jurusan_same_kaprodi_create_two_units_in_jurusan_order(self):
        guru = self.make_guru("Kaprodi Bersama", "Guru Mata Pelajaran")
        pertama = Jurusan.objects.create(
            nama="Jurusan Pertama", kode_jurusan="J1", kaprodi=guru
        )
        kedua = Jurusan.objects.create(
            nama="Jurusan Kedua", kode_jurusan="J2", kaprodi=guru
        )

        response = self.client.get(reverse("struktur_sekolah"))

        units = response.context["jurusan_units"]
        self.assertEqual(
            [unit["jurusan"] for unit in units], [pertama, kedua]
        )
        self.assertEqual([unit["kaprodi"].guru for unit in units], [guru, guru])
        self.assertEqual(response.context["stats"]["program"], 2)


class StrukturOrderTests(TestCase):
    def test_sort_struktur_nodes_uses_canonical_rank_and_id_tie_break(self):
        from .struktur import sort_struktur_nodes

        Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL"
        )
        Jurusan.objects.create(
            nama="Teknik Komputer dan Jaringan", kode_jurusan="TKJ"
        )

        def make(nama, jabatan):
            guru = StaffDanGuru.objects.create(
                nama=nama, jabatan=jabatan, deskripsi="", pendidikan="S1"
            )
            return StrukturSekolah.objects.create(guru=guru)

        unknown_awal = make("Jabatan Lain", "Jabatan Lain")
        make("Staf TU Bidang Keuangan", "Staf Tata Usaha Bidang Keuangan")
        make("Waka Kurikulum", "Wakil Kepala Sekolah Bidang Kurikulum")
        make("Kaprodi TKJ", "Ketua Program Keahlian TKJ")
        make(
            "Staf TU Bidang Administrasi Umum",
            "Staf Tata Usaha Bidang Administrasi Umum",
        )
        make("Kepala TU", "Kepala Tata Usaha")
        make("Kaprodi RPL", "Ketua Program Keahlian RPL")
        make("Waka HUBIN", "Wakil Kepala Sekolah Bidang HUBIN")
        make("Kepala Sekolah", "Kepala Sekolah")
        unknown_akhir = make("Jabatan Lain", "Jabatan Lain")

        sorted_nodes = sort_struktur_nodes(StrukturSekolah.objects.all())

        self.assertEqual(
            [node.nama_tampil for node in sorted_nodes],
            [
                "Kepala Sekolah",
                "Waka HUBIN",
                "Waka Kurikulum",
                "Kaprodi RPL",
                "Kaprodi TKJ",
                "Kepala TU",
                "Staf TU Bidang Administrasi Umum",
                "Staf TU Bidang Keuangan",
                "Jabatan Lain",
                "Jabatan Lain",
            ],
        )
        self.assertEqual(
            [node.pk for node in sorted_nodes[-2:]],
            sorted([unknown_awal.pk, unknown_akhir.pk]),
        )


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
        self.guru.mata_pelajaran.add(self.mapel)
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

    def test_guru_harus_terpaut_dengan_mapel_yang_dipilih(self):
        guru_lain = StaffDanGuru.objects.create(
            nama="Guru Mapel Lain",
            jabatan="Guru",
            deskripsi="",
            pendidikan="S1",
        )
        jadwal = JadwalPelajaran(
            kelas=self.kelas,
            hari="Selasa",
            jam_mulai=time(10, 0),
            jam_selesai=time(11, 0),
            mata_pelajaran=self.mapel,
            guru=guru_lain,
        )

        with self.assertRaises(ValidationError) as context:
            jadwal.full_clean()

        self.assertIn("guru", context.exception.message_dict)

    def test_hari_ahad_diterima_dan_jumat_bukan_pilihan(self):
        jadwal = JadwalPelajaran(
            kelas=self.kelas,
            hari="Ahad",
            jam_mulai=time(10, 0),
            jam_selesai=time(11, 0),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )

        jadwal.full_clean()
        pilihan_hari = [value for value, _ in JadwalPelajaran.HARI_CHOICES]
        self.assertIn("Ahad", pilihan_hari)
        self.assertNotIn("Jumat", pilihan_hari)

    def test_hari_jumat_ditolak_validasi(self):
        jadwal = JadwalPelajaran(
            kelas=self.kelas,
            hari="Jumat",
            jam_mulai=time(10, 0),
            jam_selesai=time(11, 0),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )

        with self.assertRaises(ValidationError) as context:
            jadwal.full_clean()

        self.assertIn("hari", context.exception.message_dict)


class EktrakurikulerHariTests(BaseTest):
    def test_filter_hari_mengikuti_hari_sekolah(self):
        response = self.client.get(reverse("extracurricular"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["days"],
            ["Semua", "Senin", "Selasa", "Rabu", "Kamis", "Sabtu", "Ahad"],
        )


class EktrakurikulerPembinaTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.kategori = ektraCategory.objects.create(name="Olahraga")
        self.pembina = "Pembina Uji"

    def _buat_ekskul(self, title, pembina=None):
        return ektra.objects.create(
            title=title,
            pembina=pembina,
            lokasi="Aula",
            content="<p>Kegiatan uji.</p>",
            jadwal="13.00 - 15.00",
            hari="Jumat",
            type_ektra="Pilihan",
            tahun=2026,
            category=self.kategori,
        )

    def test_daftar_dan_detail_menampilkan_pembina_dari_staf(self):
        obj = self._buat_ekskul("Ekskul Uji", self.pembina)

        daftar = self.client.get(reverse("extracurricular"))
        detail = self.client.get(
            reverse("extracurricular_detail", args=[obj.slug])
        )

        self.assertEqual(daftar.status_code, 200)
        self.assertEqual(detail.status_code, 200)
        self.assertContains(daftar, "Pembina Uji")
        self.assertContains(detail, "Pembina Uji")

    def test_daftar_dan_detail_menampilkan_fallback_tanpa_pembina(self):
        obj = self._buat_ekskul("Ekskul Tanpa Pembina")

        daftar = self.client.get(reverse("extracurricular"))
        detail = self.client.get(
            reverse("extracurricular_detail", args=[obj.slug])
        )

        self.assertEqual(daftar.status_code, 200)
        self.assertEqual(detail.status_code, 200)
        self.assertContains(daftar, "Belum ditentukan")
        self.assertContains(detail, "Belum ditentukan")

    def test_beranda_preview_memakai_pembina_nama(self):
        self._buat_ekskul("Ekskul Berpembina", self.pembina)
        self._buat_ekskul("Ekskul Kosong")

        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pembina Uji")
        self.assertContains(response, "Belum ditentukan")


class KelasAdminTests(BaseTest):
    def test_kelas_terdaftar_dengan_inline_jadwal(self):
        from .admin import JadwalPelajaranInline, KelasAdmin

        self.assertTrue(admin.site.is_registered(Kelas))
        self.assertIn(JadwalPelajaranInline, KelasAdmin.inlines)
        self.assertEqual(
            JadwalPelajaranInline.fields,
            ("hari", "jam_mulai", "jam_selesai", "mata_pelajaran", "guru"),
        )
        self.assertEqual(
            JadwalPelajaranInline.autocomplete_fields,
            ("mata_pelajaran",),
        )
        self.assertIn("js/admin-jadwal-guru.js", JadwalPelajaranInline.Media.js)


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
        self.guru.mata_pelajaran.add(self.mapel)
        self.guru_lain.mata_pelajaran.add(self.mapel_lain)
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

    def test_default_hari_ahad_pada_hari_minggu(self):
        JadwalPelajaran.objects.create(
            kelas=self.kelas,
            hari="Ahad",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 0),
            mata_pelajaran=self.mapel,
            guru=self.guru,
        )
        waktu_ahad = datetime(2026, 12, 27, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_ahad):
            response = self.client.get(reverse("jadwal_kelas"), {"kelas": self.kelas.id})

        self.assertEqual(response.context["hari_terpilih"], "Ahad")
        self.assertContains(response, "Matematika")

    def test_nav_hari_tanpa_jumat_dan_dengan_ahad(self):
        response = self.client.get(
            reverse("jadwal_kelas"), {"kelas": self.kelas.id, "hari": "Senin"}
        )

        self.assertEqual(
            response.context["hari_list"],
            ["Senin", "Selasa", "Rabu", "Kamis", "Sabtu", "Ahad"],
        )
        self.assertNotContains(response, "hari=Jumat")
        self.assertContains(response, "hari=Ahad")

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
        self.guru.mata_pelajaran.add(self.mapel_senin)
        self.guru_lain.mata_pelajaran.add(self.mapel_selasa)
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

    def test_beranda_menampilkan_jadwal_hari_ahad(self):
        JadwalPelajaran.objects.create(
            kelas=self.kelas,
            hari="Ahad",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 0),
            mata_pelajaran=self.mapel_senin,
            guru=self.guru,
        )
        waktu_ahad = datetime(2026, 12, 27, 8, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
        with patch("otak_aplikasi.views.timezone.localtime", return_value=waktu_ahad):
            response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jadwal Hari Ini")
        self.assertContains(response, "Matematika")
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


class StrukturJabatanGandaTests(BaseTest):
    def make_guru(self, nama, jabatan):
        return StaffDanGuru.objects.create(
            nama=nama,
            jabatan=jabatan,
            deskripsi="Bio singkat",
            pendidikan="S1",
        )

    def test_alias_jabatan_tata_usaha_dan_staff_dinormalkan(self):
        from .struktur import canonical_jabatan, is_jabatan_struktural

        self.assertEqual(
            canonical_jabatan("Kepala Tata Usaha Sekolah"),
            "Kepala Tata Usaha",
        )
        self.assertEqual(
            canonical_jabatan(
                "Staf Akademik dan Piket; Staf Kesiswaan dan Umum"
            ),
            "Staf Tata Usaha Bidang Akademik dan Piket; "
            "Staf Tata Usaha Bidang Kesiswaan dan Umum",
        )
        self.assertEqual(
            canonical_jabatan("Staf Sarpras dan Teknis"),
            "Staf Tata Usaha Bidang Sarana dan Prasarana",
        )
        for jabatan in (
            "Kepala Tata Usaha Sekolah",
            "Staf Akademik dan Piket; Staf Kesiswaan dan Umum",
            "Staf Sarpras dan Teknis",
        ):
            self.assertTrue(is_jabatan_struktural(jabatan))

    def test_sync_struktur_mendukung_jabatan_ganda_tata_usaha(self):
        from .struktur import sync_struktur_sekolah

        self.make_guru("Kepala Uji", "Kepala Sekolah")
        tu = self.make_guru("Kepala TU Uji", "Kepala Tata Usaha Sekolah")
        staf = self.make_guru(
            "Staf TU Ganda",
            "Staf Akademik dan Piket; Staf Kesiswaan dan Umum",
        )

        sync_struktur_sekolah()

        tu_node = StrukturSekolah.objects.get(guru=tu)
        staf_node = StrukturSekolah.objects.get(guru=staf)
        self.assertEqual(tu_node.jabatan_tampil, "Kepala Tata Usaha")
        self.assertEqual(staf_node.induk_id, tu_node.id)
        self.assertEqual(
            staf_node.jabatan_tampil,
            "Staf Tata Usaha Bidang Akademik dan Piket; "
            "Staf Tata Usaha Bidang Kesiswaan dan Umum",
        )


class StrukturAliasFotoTests(BaseTest):
    def make_guru(self, nama, jabatan):
        return StaffDanGuru.objects.create(
            nama=nama,
            jabatan=jabatan,
            deskripsi="Bio singkat",
            pendidikan="S1",
        )

    def test_label_foto_waka_dan_kaprodi_dikenali(self):
        from .struktur import canonical_jabatan, is_jabatan_struktural

        cases = {
            "Wakil Kepala Bidang Kurikulum": (
                "Wakil Kepala Sekolah Bidang Kurikulum"
            ),
            "Wakil Kepala Bidang Kesiswaan": (
                "Wakil Kepala Sekolah Bidang Kesiswaan"
            ),
            "Wakil Kepala Hubin & BKK": (
                "Wakil Kepala Sekolah Bidang HUBIN"
            ),
            "Kepala Kompetensi Keahlian TKJ": (
                "Ketua Program Keahlian TKJ"
            ),
            "Kepala Kompetensi Keahlian RPL": (
                "Ketua Program Keahlian RPL"
            ),
            "Kepala Kompetensi Keahlian Desain Produksi Busana - APHPJ": (
                "Ketua Program Keahlian DPB; Ketua Program Keahlian APHPi"
            ),
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(canonical_jabatan(raw), expected)
                self.assertTrue(is_jabatan_struktural(raw))

    def test_halaman_struktur_menampilkan_tu_dan_kaprodi_dari_label_foto(self):
        from .models import Jurusan

        tkj = Jurusan.objects.create(
            nama="Teknik Komputer Jaringan Uji", kode_jurusan="TKJ"
        )
        rpl = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak Uji", kode_jurusan="RPL"
        )
        self.make_guru("Kepala Sekolah Uji", "Kepala Sekolah")
        self.make_guru("Kepala TU Uji", "Kepala Tata Usaha Sekolah")
        self.make_guru("Staf TU Ganda Uji", "Staf Akademik dan Piket; Staf Kesiswaan dan Umum")
        kaprodi_tkj = self.make_guru(
            "Kaprodi TKJ Uji", "Kepala Kompetensi Keahlian TKJ"
        )
        kaprodi_rpl = self.make_guru(
            "Kaprodi RPL Uji", "Kepala Kompetensi Keahlian RPL"
        )
        tkj.kaprodi = kaprodi_tkj
        tkj.save()
        rpl.kaprodi = kaprodi_rpl
        rpl.save()

        response = self.client.get("/struktur-sekolah/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kepala TU Uji")
        self.assertContains(response, "Staf TU Ganda Uji")
        self.assertContains(response, "Kaprodi TKJ Uji")
        self.assertContains(response, "Kaprodi RPL Uji")
        self.assertContains(response, "Tenaga kependidikan")
        self.assertEqual(
            {unit["jurusan"] for unit in response.context["jurusan_units"]},
            {rpl, tkj},
        )


class GZipMiddlewareTests(SimpleTestCase):
    """GZip respons teks tanpa meng-gzip media biner atau lampiran."""

    def _run(self, response, path="/static/css/app.css"):
        from .middleware import GZipSkipMediaMiddleware

        request = RequestFactory().get(path, HTTP_ACCEPT_ENCODING="gzip")
        return GZipSkipMediaMiddleware(lambda req: response)(request)

    def test_respons_teks_tetap_digzip(self):
        for content_type in ("text/html", "text/css", "application/javascript"):
            with self.subTest(content_type=content_type):
                response = HttpResponse("x" * 2000, content_type=content_type)
                self.assertEqual(
                    self._run(response).get("Content-Encoding"),
                    "gzip",
                )

    def test_static_css_streaming_dari_whitenoise_digzip(self):
        response = StreamingHttpResponse(
            iter([b"body { color: red; }" * 100]),
            content_type="text/css",
        )
        self.assertEqual(
            self._run(response, path="/static/css/app.css").get("Content-Encoding"),
            "gzip",
        )

    def test_media_image_tidak_digzip(self):
        for path in ("/media/galeri/hero.webp", "/static/images/logo.webp"):
            with self.subTest(path=path):
                response = StreamingHttpResponse(
                    iter([b"\x00" * 2000]),
                    content_type="image/webp",
                )
                self.assertIsNone(
                    self._run(response, path=path).get("Content-Encoding")
                )

    def test_respons_attachment_tidak_digzip(self):
        response = HttpResponse("lampiran " * 500, content_type="text/plain")
        response["Content-Disposition"] = 'attachment; filename="lampiran.txt"'
        self.assertIsNone(
            self._run(response, path="/download/lampiran").get("Content-Encoding")
        )


class ErrorPageTests(TestCase):
    """Uji halaman error kustom (400, 403, 404, 500) render dengan benar."""

    def test_error_templates_render_with_debug_false(self):
        from django.test.utils import override_settings
        from django.template.loader import render_to_string

        with override_settings(DEBUG=False):
            for code in ["400", "403", "404", "500"]:
                html = render_to_string(f"errors/{code}.html")
                self.assertIn(code, html)
