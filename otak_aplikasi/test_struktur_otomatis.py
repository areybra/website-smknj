from django import forms
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Jurusan, MataPelajaran, StaffDanGuru, StrukturSekolah


class StrukturOtomatisTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            "admin-struktur", "admin-struktur@example.com", "pass"
        )
        cls.jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL"
        )
        cls.mapel = MataPelajaran.objects.create(nama="Pemrograman")

    def setUp(self):
        self.client.force_login(self.superuser)

    def staff_data(self, nama, jabatan, **overrides):
        data = {
            "nama": nama,
            "jabatan": jabatan,
            "masa_jabatan": "",
            "pendidikan": "S1",
            "is_produktif": "",
            "mata_pelajaran": [self.mapel.pk],
            "jurusan": [self.jurusan.pk],
            "deskripsi": "-",
            "_save": "Simpan",
        }
        data.update(overrides)
        return data

    def add_staff(self, nama, jabatan, **overrides):
        return self.client.post(
            reverse("admin:otak_aplikasi_staffdanguru_add"),
            self.staff_data(nama, jabatan, **overrides),
        )

    def test_add_form_uses_select_with_structure_jabatan_choices(self):
        guru = StaffDanGuru.objects.create(
            nama="Kepala", jabatan="Kepala Sekolah", deskripsi="-", pendidikan="S1"
        )
        StrukturSekolah.objects.create(guru=guru)

        response = self.client.get(
            reverse("admin:otak_aplikasi_staffdanguru_add")
        )

        self.assertEqual(response.status_code, 200)
        field = response.context["adminform"].form.fields["jabatan"]
        self.assertIsInstance(field.widget, forms.Select)
        values = [value for value, label in field.choices]
        for expected in (
            "Kepala Sekolah",
            "Wakil Kepala Sekolah Bidang HUBIN",
            "Wakil Kepala Sekolah Bidang Kurikulum",
            "Ketua Program Keahlian RPL",
            "Kepala Tata Usaha",
            "Staf Tata Usaha Bidang Keuangan",
            "Guru Mata Pelajaran",
            "Pembina Osis Putra",
            "Pembina Osis Putri",
            "Koordinator KPK Putra",
            "Koordinator KPK Putri",
            "Koord. Keagamaan & Madin",
            "Kepala Laboratorium",
            "Staf Sarpas, Laboran",
            "Bendahara Sekolah",
            "Staf Akademik, Kesiswaan",
        ):
            self.assertIn(expected, values)
        self.assertNotIn("Wakil Kepala Sekolah Bidang Humas", values)

    def test_admin_save_builds_struktur_hierarchy(self):
        for nama, jabatan in (
            ("Kepala Uji", "Kepala Sekolah"),
            ("Waka Kurikulum Uji", "Wakil Kepala Sekolah Bidang Kurikulum"),
            ("Kaprodi Uji", "Ketua Program Keahlian RPL"),
            ("Kepala TU Uji", "Kepala Tata Usaha"),
            ("Staf TU Uji", "Staf Tata Usaha Bidang Keuangan"),
        ):
            response = self.add_staff(nama, jabatan)
            self.assertEqual(response.status_code, 302)

        self.assertEqual(StrukturSekolah.objects.count(), 5)
        root = StrukturSekolah.objects.get(guru__nama="Kepala Uji")
        waka = StrukturSekolah.objects.get(guru__nama="Waka Kurikulum Uji")
        kaprodi = StrukturSekolah.objects.get(guru__nama="Kaprodi Uji")
        kepala_tu = StrukturSekolah.objects.get(guru__nama="Kepala TU Uji")
        staf_tu = StrukturSekolah.objects.get(guru__nama="Staf TU Uji")

        self.assertIsNone(root.induk)
        self.assertEqual(waka.induk, root)
        self.assertEqual(kaprodi.induk, waka)
        self.assertEqual(kepala_tu.induk, root)
        self.assertEqual(staf_tu.induk, kepala_tu)

        self.jurusan.kaprodi = kaprodi.guru
        self.jurusan.save()
        response = self.client.get(reverse("struktur_sekolah"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["pimpinan_root"], root)
        self.assertEqual(response.context["waka_nodes"], [waka])
        self.assertEqual(response.context["tata_usaha"], kepala_tu)
        self.assertEqual(response.context["tata_usaha_staff"], [staf_tu])
        self.assertEqual(
            [unit["kaprodi"] for unit in response.context["jurusan_units"]],
            [kaprodi],
        )

    def test_admin_save_reuses_node_for_existing_guru(self):
        staff = StaffDanGuru.objects.create(
            nama="Kepala Lama",
            jabatan="Kepala Sekolah",
            deskripsi="-",
            pendidikan="S1",
        )
        node = StrukturSekolah.objects.create(guru=staff)

        response = self.client.post(
            reverse(
                "admin:otak_aplikasi_staffdanguru_change", args=[staff.pk]
            ),
            self.staff_data("Kepala Baru", "Kepala Sekolah"),
        )

        self.assertEqual(response.status_code, 302)
        staff.refresh_from_db()
        self.assertEqual(staff.nama, "Kepala Baru")
        self.assertEqual(StrukturSekolah.objects.count(), 1)
        self.assertTrue(
            StrukturSekolah.objects.filter(pk=node.pk, guru=staff).exists()
        )

    def test_admin_save_creates_node_bound_to_new_guru(self):
        response = self.add_staff("Kepala Baru", "Kepala Sekolah")

        self.assertEqual(response.status_code, 302)
        staff = StaffDanGuru.objects.get(nama="Kepala Baru")
        self.assertEqual(StrukturSekolah.objects.count(), 1)
        self.assertEqual(StrukturSekolah.objects.get().guru, staff)

    def test_edit_staff_jabatan_to_guru_removes_node(self):
        self.assertEqual(
            self.add_staff(
                "Waka Uji", "Wakil Kepala Sekolah Bidang Kurikulum"
            ).status_code,
            302,
        )
        staff = StaffDanGuru.objects.get(nama="Waka Uji")
        node = StrukturSekolah.objects.get(guru=staff)

        response = self.client.post(
            reverse(
                "admin:otak_aplikasi_staffdanguru_change", args=[staff.pk]
            ),
            self.staff_data("Waka Uji", "Guru Mata Pelajaran"),
        )

        self.assertEqual(response.status_code, 302)
        staff.refresh_from_db()
        self.assertEqual(staff.jabatan, "Guru Mata Pelajaran")
        self.assertFalse(StrukturSekolah.objects.filter(pk=node.pk).exists())

    def test_delete_staff_removes_node(self):
        self.assertEqual(
            self.add_staff("Kepala Uji", "Kepala Sekolah").status_code, 302
        )
        staff = StaffDanGuru.objects.get(nama="Kepala Uji")
        node = StrukturSekolah.objects.get(guru=staff)

        response = self.client.post(
            reverse(
                "admin:otak_aplikasi_staffdanguru_delete", args=[staff.pk]
            ),
            {"post": "yes"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(StaffDanGuru.objects.filter(pk=staff.pk).exists())
        self.assertFalse(StrukturSekolah.objects.filter(pk=node.pk).exists())

    def test_delete_kepala_staff_moves_children_to_root(self):
        self.assertEqual(
            self.add_staff("Kepala Uji", "Kepala Sekolah").status_code, 302
        )
        self.assertEqual(
            self.add_staff(
                "Waka Uji", "Wakil Kepala Sekolah Bidang Kurikulum"
            ).status_code,
            302,
        )
        kepala = StaffDanGuru.objects.get(nama="Kepala Uji")
        waka = StaffDanGuru.objects.get(nama="Waka Uji")
        waka_node = StrukturSekolah.objects.get(guru=waka)
        self.assertEqual(waka_node.induk.guru, kepala)

        response = self.client.post(
            reverse(
                "admin:otak_aplikasi_staffdanguru_delete", args=[kepala.pk]
            ),
            {"post": "yes"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(StaffDanGuru.objects.filter(pk=kepala.pk).exists())
        waka_node.refresh_from_db()
        self.assertIsNone(waka_node.induk)
