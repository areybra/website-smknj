from django.contrib import admin
from django.core.cache import cache
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.db import models
from django.test import TestCase

from .models import (
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Kompetensi,
    KontakSosial,
    Layanan,
    StaffDanGuru,
    StrukturSekolah,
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

    def test_identitas_lengkap_dan_href(self):
        identitas = IdentitasSekolah.objects.create(
            nomer_telepon="+62 812",
            email="sekolah@example.com",
            alamat=" Jl. Uji ",
            desa="Desa",
            kecamatan="Kec",
            kota="Kota",
        )

        self.assertEqual(identitas.alamat_lengkap, "Jl. Uji, Desa, Kec, Kota")
        self.assertEqual(identitas.telepon_href, "tel:+62 812")
        self.assertEqual(identitas.email_href, "mailto:sekolah@example.com")

    def test_identitas_kosong_tidak_memiliki_href(self):
        identitas = IdentitasSekolah.objects.create(nama="  Sekolah   Uji  ")

        self.assertEqual(identitas.alamat_lengkap, "")
        self.assertEqual(identitas.telepon_href, "")
        self.assertEqual(identitas.email_href, "")
        self.assertEqual(identitas.nama, "  Sekolah   Uji  ")

    def test_identitas_alamat_lengkap_merapikan_spasi(self):
        identitas = IdentitasSekolah.objects.create(
            alamat="  Jl.   Uji  ",
            desa="  Desa  ",
            kecamatan="",
            kota="  Kota   Baru ",
        )

        self.assertEqual(identitas.alamat_lengkap, "Jl. Uji, Desa, Kota Baru")

    def test_kontak_sosial_rejects_mailto_and_tel(self):
        for url in ("mailto:a@example.com", "TEL:+6281", " MailTo:a@b.c"):
            with self.subTest(url=url):
                obj = KontakSosial(nama="Uji", url=url)
                with self.assertRaises(ValidationError) as ctx:
                    obj.clean()
                self.assertIn("IdentitasSekolah", str(ctx.exception))

    def test_kontak_sosial_position_choices_only_four(self):
        self.assertEqual(
            set(KontakSosial.Posisi.values),
            {"atas", "kanan_atas", "kanan_bawah", "bawah"},
        )
        self.assertIn("kiri_atas", KontakSosial.POSISI_CLASS)
        self.assertIn("kiri_bawah", KontakSosial.POSISI_CLASS)
        self.assertIn(
            "IdentitasSekolah",
            KontakSosial._meta.get_field("url").help_text,
        )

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

    def test_struktur_node_reads_all_display_data_from_guru(self):
        guru = StaffDanGuru.objects.create(
            nama="Kepala Uji",
            jabatan="Kepala Sekolah",
            deskripsi="",
            pendidikan="S1",
        )
        node = StrukturSekolah.objects.create(guru=guru)

        self.assertEqual(node.nama_tampil, "Kepala Uji")
        self.assertEqual(node.jabatan_tampil, "Kepala Sekolah")
        self.assertIsNone(node.foto_src)

    def test_struktur_guru_is_required_one_to_one_with_protect(self):
        field = StrukturSekolah._meta.get_field("guru")
        self.assertIsInstance(field, models.OneToOneField)
        self.assertIs(field.remote_field.on_delete, models.PROTECT)
        self.assertFalse(field.null)
        for removed_field in ("nama", "jabatan", "foto"):
            with self.subTest(field=removed_field):
                with self.assertRaises(FieldDoesNotExist):
                    StrukturSekolah._meta.get_field(removed_field)

    def test_struktur_sync_matches_node_by_guru(self):
        from .struktur import sync_struktur_sekolah

        guru = StaffDanGuru.objects.create(
            nama="Kepala Uji",
            jabatan="Kepala Sekolah",
            deskripsi="",
            pendidikan="S1",
        )
        sync_struktur_sekolah()
        sync_struktur_sekolah()

        self.assertEqual(StrukturSekolah.objects.filter(guru=guru).count(), 1)
        self.assertFalse(hasattr(StrukturSekolah, "nama"))
        self.assertFalse(hasattr(StrukturSekolah, "jabatan"))

    def test_delete_kepala_sekolah_moves_children_to_root(self):
        from .struktur import delete_struktur_for_guru

        root_guru = StaffDanGuru.objects.create(
            nama="Kepala Uji",
            jabatan="Kepala Sekolah",
            deskripsi="",
            pendidikan="S1",
        )
        waka_guru = StaffDanGuru.objects.create(
            nama="Waka Uji",
            jabatan="Wakil Kepala Sekolah Bidang Kurikulum",
            deskripsi="",
            pendidikan="S1",
        )
        root = StrukturSekolah.objects.create(guru=root_guru)
        child = StrukturSekolah.objects.create(guru=waka_guru, induk=root)

        delete_struktur_for_guru(root_guru)

        child.refresh_from_db()
        self.assertIsNone(child.induk)

    def test_get_jabatan_choices_reads_node_guru_jabatan(self):
        from .struktur import get_jabatan_choices

        guru = StaffDanGuru.objects.create(
            nama="Koordinator Uji",
            jabatan="Koordinator Khusus Uji",
            deskripsi="",
            pendidikan="S1",
        )
        StrukturSekolah.objects.create(guru=guru)

        values = [value for value, _ in get_jabatan_choices()]

        self.assertIn("Koordinator Khusus Uji", values)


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

    def test_struktur_signal_clears_cache(self):
        guru = StaffDanGuru.objects.create(
            nama="Kepala Signal",
            jabatan="Kepala Sekolah",
            deskripsi="",
            pendidikan="S1",
        )
        cache.set("struktur_probe", "x")
        node = StrukturSekolah.objects.create(guru=guru)
        self.assertIsNone(cache.get("struktur_probe"))

        cache.set("struktur_probe", "x")
        node.delete()
        self.assertIsNone(cache.get("struktur_probe"))
