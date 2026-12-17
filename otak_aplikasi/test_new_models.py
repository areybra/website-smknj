from datetime import date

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
    ProfilSekolah,
    Siswa,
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

    def test_profil_sekolah_and_visi_misi_defaults(self):
        profil = ProfilSekolah.objects.create(kalimat="Profil singkat")
        visi_misi = VisiMisi.objects.create(kalimat="Visi\nVisi sekolah\nMisi\n1. Misi")

        self.assertEqual(profil.kalimat, "Profil singkat")
        self.assertFalse(profil.foto)
        self.assertFalse(visi_misi.foto)
        self.assertIsNotNone(profil.created_at)
        self.assertIsNotNone(visi_misi.updated_at)

    def test_kata_alumni_defaults_and_ordering(self):
        first = KataAlumni.objects.create(nama="Alumni A", pesan="Pesan A")
        second = KataAlumni.objects.create(nama="Alumni B", pesan="Pesan B")

        self.assertEqual(first.pekerjaan, "")
        self.assertEqual(list(KataAlumni.objects.all()), [first, second])

    def test_siswa_defaults_and_index(self):
        siswa = Siswa.objects.create(
            nama="Siswa Uji",
            nisn="1234567890",
            tanggal_lahir=date(2008, 1, 2),
        )

        self.assertEqual(siswa.status_kelulusan, "LULUS")
        self.assertFalse(siswa.pdf_skl)
        self.assertEqual(siswa.keterangan, "")
        self.assertTrue(Siswa._meta.get_field("nisn").db_index)
        self.assertEqual(
            [choice[0] for choice in Siswa._meta.get_field("status_kelulusan").choices],
            ["LULUS", "TIDAK LULUS"],
        )


class NewFieldsTests(TestCase):
    def test_jurusan_tujuan_field(self):
        field = Jurusan._meta.get_field("tujuan")
        self.assertIsInstance(field, models.TextField)
        self.assertTrue(field.blank)
        self.assertTrue(field.null)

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
            ProfilSekolah,
            VisiMisi,
            KataAlumni,
            Siswa,
        ):
            with self.subTest(model=model.__name__):
                self.assertTrue(admin.site.is_registered(model))

    def test_layanan_admin_configuration(self):
        model_admin = admin.site._registry[Layanan]
        self.assertIn("urutan", model_admin.list_display)
        self.assertIn("urutan", model_admin.list_editable)

    def test_siswa_admin_configuration(self):
        model_admin = admin.site._registry[Siswa]
        self.assertEqual(
            list(model_admin.list_display),
            ["nama", "nisn", "tanggal_lahir", "status_kelulusan"],
        )
        self.assertTrue(model_admin.search_fields)
        self.assertTrue(model_admin.list_filter)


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
            lambda: ProfilSekolah.objects.create(kalimat="Profil"),
            lambda: VisiMisi.objects.create(kalimat="Visi"),
            lambda: KataAlumni.objects.create(nama="Alumni", pesan="Pesan"),
            lambda: Siswa.objects.create(
                nama="Siswa", nisn="999", tanggal_lahir=date(2008, 1, 1)
            ),
        ]
        for make_instance in instances:
            with self.subTest(index=instances.index(make_instance)):
                cache.set("new_model_probe", "x")
                instance = make_instance()
                self.assertIsNone(cache.get("new_model_probe"))

                cache.set("new_model_probe", "x")
                instance.delete()
                self.assertIsNone(cache.get("new_model_probe"))
