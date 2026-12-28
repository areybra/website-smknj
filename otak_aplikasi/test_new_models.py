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
    ektra,
    ektraCategory,
)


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

    def test_staff_email_defaults_to_empty(self):
        staff = StaffDanGuru.objects.create(
            nama="Staf Email",
            jabatan="Guru Mata Pelajaran",
            deskripsi="",
            pendidikan="S1",
        )
        self.assertEqual(staff.email, "")
        self.assertTrue(StaffDanGuru._meta.get_field("email").blank)

    def test_kaprodi_relation_allows_shared_staff_and_set_null(self):
        staff = StaffDanGuru.objects.create(
            nama="Kaprodi Bersama",
            jabatan="Ketua Program Keahlian RPL",
            deskripsi="",
            pendidikan="S1",
        )
        rpl = Jurusan.objects.create(
            nama="RPL", kode_jurusan="RPL", kaprodi=staff
        )
        tkj = Jurusan.objects.create(
            nama="TKJ", kode_jurusan="TKJ", kaprodi=staff
        )
        self.assertEqual(rpl.kaprodi, staff)
        self.assertEqual(tkj.kaprodi, staff)
        self.assertEqual(list(staff.jurusan_dipimpin.all()), [rpl, tkj])

        staff.delete()
        rpl.refresh_from_db()
        tkj.refresh_from_db()
        self.assertIsNone(rpl.kaprodi)
        self.assertIsNone(tkj.kaprodi)

    def test_ektra_pembina_nama_uses_staff_or_fallback(self):
        kategori = ektraCategory.objects.create(name="Uji")
        tanpa = ektra.objects.create(
            title="Tanpa Pembina",
            category=kategori,
            lokasi="Aula",
            jadwal="13.00 - 15.00",
            hari="Jumat",
            type_ektra="Pilihan",
            tahun=2026,
        )
        self.assertEqual(tanpa.pembina_nama, "Belum ditentukan")
        guru = StaffDanGuru.objects.create(
            nama="Pembina Uji",
            jabatan="Guru Mata Pelajaran",
            deskripsi="",
            pendidikan="S1",
        )
        tanpa.pembina = guru
        tanpa.save()
        self.assertEqual(tanpa.pembina_nama, "Pembina Uji")


class NewModelsAdminTests(TestCase):
    def test_all_new_models_registered(self):
        for model in (
            Layanan,
            IdentitasSekolah,
            KataAlumni,
        ):
            with self.subTest(model=model.__name__):
                self.assertTrue(admin.site.is_registered(model))

    def test_layanan_admin_configuration(self):
        model_admin = admin.site._registry[Layanan]
        self.assertNotIn("urutan", model_admin.list_display)
        self.assertNotIn("urutan", model_admin.list_editable)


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
