from django.contrib import admin
from django.core.cache import cache
from django.db import models
from django.test import TestCase

from .models import (
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Kompetensi,
    Layanan,
    StaffDanGuru,
    VisiMisi,
)


class VisiMisiParsingTests(TestCase):
    def test_parses_crlf_format_and_strips_misi_numbers(self):
        visi_misi = VisiMisi(
            kalimat=(
                "Visi\r\n"
                "Menjadi sekolah unggul.\r\n"
                "\r\n"
                "Misi\r\n"
                "1. Mengembangkan akademik.\r\n"
                "2. Membentuk karakter.\r\n"
            )
        )

        self.assertEqual(visi_misi.visi_text, "Menjadi sekolah unggul.")
        self.assertEqual(
            visi_misi.misi_items,
            ["Mengembangkan akademik.", "Membentuk karakter."],
        )

    def test_parses_lf_format_with_blank_lines(self):
        visi_misi = VisiMisi(
            kalimat="Visi\nVisi kami\n\nMisi\n\n1) Misi satu\n\n2. Misi dua\n"
        )

        self.assertEqual(visi_misi.visi_text, "Visi kami")
        self.assertEqual(visi_misi.misi_items, ["Misi satu", "Misi dua"])

    def test_unknown_format_returns_full_text_and_empty_misi(self):
        kalimat = "Teks bebas tanpa penanda"
        visi_misi = VisiMisi(kalimat=kalimat)

        self.assertEqual(visi_misi.visi_text, kalimat)
        self.assertEqual(visi_misi.misi_items, [])

    def test_misi_before_visi_is_treated_as_unknown_format(self):
        kalimat = "Misi\n1. Misi\nVisi\nVisi kami"
        visi_misi = VisiMisi(kalimat=kalimat)

        self.assertEqual(visi_misi.visi_text, kalimat)
        self.assertEqual(visi_misi.misi_items, [])

    def test_empty_kalimat(self):
        visi_misi = VisiMisi()

        self.assertEqual(visi_misi.visi_text, "")
        self.assertEqual(visi_misi.misi_items, [])


class NewModelDefaultsTests(TestCase):
    def test_layanan_defaults_and_ordering(self):
        kedua = Layanan.objects.create(nama="Kedua", urutan=2)
        pertama = Layanan.objects.create(nama="Pertama")
        nol = Layanan.objects.create(nama="Nol")

        self.assertEqual(pertama.urutan, 0)
        self.assertEqual(pertama.icon, "")
        self.assertEqual(pertama.deskripsi, "")
        self.assertEqual(
            list(Layanan.objects.all()),
            [pertama, nol, kedua],
        )
        self.assertIsNotNone(pertama.created_at)
        self.assertIsNotNone(pertama.updated_at)

    def test_identitas_sekolah_blank_defaults(self):
        identitas = IdentitasSekolah.objects.create()

        for field_name in (
            "nama",
            "tahun_berdiri",
            "tahun_beroperasi",
            "nsm",
            "npsn",
            "npwp",
            "status_akreditasi",
            "yayasan_penyelenggara",
            "nomer_telepon",
            "email",
            "website",
            "alamat",
            "desa",
            "kecamatan",
            "kota",
        ):
            field = IdentitasSekolah._meta.get_field(field_name)
            self.assertTrue(field.blank)
            self.assertEqual(getattr(identitas, field_name), "")
        self.assertIsNotNone(identitas.created_at)
        self.assertIsNotNone(identitas.updated_at)

    def test_visi_misi_defaults(self):
        visi_misi = VisiMisi.objects.create(kalimat="Visi\nVisi sekolah\nMisi\n1. Misi")

        self.assertIsNotNone(visi_misi.created_at)
        self.assertIsNotNone(visi_misi.updated_at)

    def test_kata_alumni_defaults_and_ordering(self):
        first = KataAlumni.objects.create(nama="Alumni A", pesan="Pesan A")
        second = KataAlumni.objects.create(nama="Alumni B", pesan="Pesan B")

        self.assertEqual(first.pekerjaan, "")
        self.assertEqual(list(KataAlumni.objects.all()), [first, second])


class NewFieldsTests(TestCase):
    def test_kompetensi_deskripsi_field(self):
        field = Kompetensi._meta.get_field("deskripsi")
        self.assertIsInstance(field, models.TextField)
        self.assertTrue(field.blank)
        self.assertEqual(field.default, "")

        jurusan = Jurusan.objects.create(nama="RPL", kode_jurusan="RPL")
        kompetensi = Kompetensi.objects.create(jurusan=jurusan, nama="Coding", tipe="Hard")
        self.assertEqual(kompetensi.deskripsi, "")

    def test_staff_masa_jabatan_field(self):
        field = StaffDanGuru._meta.get_field("masa_jabatan")
        self.assertIsInstance(field, models.CharField)
        self.assertEqual(field.max_length, 100)
        self.assertTrue(field.blank)
        self.assertTrue(field.null)


class NewModelsAdminTests(TestCase):
    def test_all_new_models_registered(self):
        for model in (
            Layanan,
            IdentitasSekolah,
            VisiMisi,
            KataAlumni,
        ):
            with self.subTest(model=model.__name__):
                self.assertTrue(admin.site.is_registered(model))

    def test_layanan_admin_configuration(self):
        model_admin = admin.site._registry[Layanan]
        self.assertIn("urutan", model_admin.list_display)
        self.assertIn("urutan", model_admin.list_editable)


class NewModelsSignalTests(TestCase):
    def test_save_and_delete_clear_cache(self):
        cache.set("new_model_probe", "x")
        layanan = Layanan.objects.create(nama="Layanan Signal")
        self.assertIsNone(cache.get("new_model_probe"))

        cache.set("new_model_probe", "x")
        layanan.delete()
        self.assertIsNone(cache.get("new_model_probe"))

    def test_other_new_models_clear_cache(self):
        instances = [
            lambda: IdentitasSekolah.objects.create(nama="Sekolah"),
            lambda: VisiMisi.objects.create(kalimat="Visi"),
            lambda: KataAlumni.objects.create(nama="Alumni", pesan="Pesan"),
        ]
        for make_instance in instances:
            with self.subTest(index=instances.index(make_instance)):
                cache.set("new_model_probe", "x")
                instance = make_instance()
                self.assertIsNone(cache.get("new_model_probe"))

                cache.set("new_model_probe", "x")
                instance.delete()
                self.assertIsNone(cache.get("new_model_probe"))
