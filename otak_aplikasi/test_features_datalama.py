import shutil
import tempfile
from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import (
    FasilitasLab,
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Layanan,
    MataPelajaran,
    MitraIndustri,
    PeralatanLab,
    StaffDanGuru,
    StrukturSekolah,
    ektra,
)

TEMP_MEDIA = tempfile.mkdtemp(prefix="smknj_feature_media_")


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class FeaturesDatalamaTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")

        self.layanan = Layanan.objects.create(
            icon="fas fa-laptop",
            nama="Fasilitas Lengkap",
            deskripsi="Media pembelajaran berkualitas premium",
            urutan=1,
        )
        self.alumni = KataAlumni.objects.create(
            nama="Rahmad Hidayatullah",
            pekerjaan="Kepala Jurusan RPL",
            pesan="Terima kasih SMK Nurul Jadid atas pengalaman berharga.",
        )
        IdentitasSekolah.objects.all().delete()
        self.identitas = IdentitasSekolah.objects.create(
            nama="SMK Nurul Jadid",
            npsn="20512345",
            status_akreditasi="A",
            tahun_berdiri="2005",
        )

    def test_beranda_menampilkan_layanan_dan_kata_alumni(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Fasilitas Lengkap")
        self.assertContains(response, "fas fa-laptop")
        self.assertContains(response, "Rahmad Hidayatullah")
        self.assertContains(response, "Terima kasih SMK Nurul Jadid atas pengalaman berharga.")
        self.assertContains(response, "SMK Nurul Jadid")
        self.assertContains(response, "Menjadi SMK Pusat Keunggulan yang mencetak tenaga kerja profesional")

    def test_beranda_menampilkan_slider_kata_alumni_dan_ikon_kontak(self):
        KataAlumni.objects.create(
            nama="Alumni Dua",
            pekerjaan="Network Engineer",
            pesan="Pesan alumni kedua.",
        )

        response = self.client.get(reverse("home"))

        self.assertContains(response, 'id="alumni-slider-track"')
        self.assertContains(response, "data-alumni-slide>", count=2)
        self.assertContains(response, 'id="alumni-prev"')
        self.assertContains(response, 'id="alumni-next"')
        self.assertContains(response, "WhatsApp")
        self.assertContains(response, "Instagram")
        self.assertContains(response, "YouTube")

    def test_beranda_menampilkan_slider_mitra_dudi_tanpa_duplikat(self):
        rpl = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            slug="rekayasa-perangkat-lunak",
        )
        tkj = Jurusan.objects.create(
            nama="Teknik Komputer Jaringan",
            kode_jurusan="TKJ",
            slug="teknik-komputer-jaringan",
        )
        MitraIndustri.objects.create(jurusan=rpl, nama="PT Telkom Indonesia")
        MitraIndustri.objects.create(jurusan=tkj, nama="pt telkom indonesia")
        MitraIndustri.objects.create(jurusan=rpl, nama="Bank Jatim")

        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="dudi-slider-track"')
        self.assertNotContains(response, "2 Mitra")
        self.assertNotContains(response, "Dunia Usaha &amp; Dunia Industri")
        mitra_list = response.context["mitra_industri_list"]
        self.assertEqual(
            [mitra.nama for mitra in mitra_list],
            ["Bank Jatim", "PT Telkom Indonesia"],
        )
        # Satu putaran marquee selalu cukup lebar untuk mengisi layar.
        marquee_items = response.context["mitra_marquee_items"]
        self.assertGreaterEqual(len(marquee_items), 12)
        self.assertEqual(marquee_items[:2], mitra_list)

    def test_beranda_menyembunyikan_slider_saat_mitra_dudi_belum_ada(self):
        response = self.client.get(reverse("home"))

        self.assertNotContains(response, 'id="dudi-slider-track"')
        self.assertNotContains(response, "Data mitra DUDI belum tersedia.")
        self.assertNotContains(response, "Mitra DUDI")

    def test_pusat_keunggulan_memendekkan_deskripsi_jurusan(self):
        deskripsi_panjang = "Program keahlian dengan penjelasan yang sangat panjang. " * 8
        Jurusan.objects.create(
            nama="Desain Komunikasi Visual",
            kode_jurusan="DKV",
            slug="desain-komunikasi-visual",
            deskripsi_lengkap=f"<p>{deskripsi_panjang}</p>",
        )

        response = self.client.get(reverse("home"))

        self.assertContains(response, "Program keahlian dengan penjelasan yang sangat panjang.")
        self.assertNotContains(response, deskripsi_panjang.strip())
        self.assertNotContains(response, "<p>Program keahlian")

    def test_fasilitas_menampilkan_lab_sesuai_jurusan(self):
        jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            slug="rekayasa-perangkat-lunak",
        )
        lab = FasilitasLab.objects.create(
            jurusan=jurusan,
            nama_lab="Lab Rekayasa Perangkat Lunak",
            deskripsi="Lab praktik pemrograman.",
            icon="code",
        )
        PeralatanLab.objects.create(
            fasilitas_lab=lab,
            nama_peralatan="Komputer Workstation Pengembangan",
            kategori="Workstation",
        )

        response = self.client.get(reverse("facilities"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Lab Rekayasa Perangkat Lunak")
        self.assertContains(response, "Komputer Workstation Pengembangan")
        self.assertContains(response, "Rekayasa Perangkat Lunak")

    def test_fitur_kelulusan_sudah_dihapus(self):
        response = self.client.get(reverse("home"))

        self.assertNotContains(response, "Cek Kelulusan")
        self.assertEqual(self.client.get("/kelulusan/").status_code, 404)

    def test_profil_menampilkan_visi_statis_dan_identitas(self):
        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Kalimat profil lama yang tidak ditampilkan.")
        self.assertContains(response, "Menjadi SMK Pusat Keunggulan yang mencetak tenaga kerja profesional")
        self.assertContains(response, "Menyelenggarakan pendidikan kejuruan yang berbasis kompetensi")
        self.assertContains(response, "Membentuk lulusan yang agamis dan berakhlakul karimah")
        self.assertContains(response, "20512345")


class SeedCommandTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_seed_dummy_mengisi_kaprodi_pembina_dan_struktur(self):
        call_command("seed_dummy", stdout=StringIO())

        jurusan_list = list(Jurusan.objects.all())
        self.assertEqual(len(jurusan_list), 6)
        for jurusan in jurusan_list:
            with self.subTest(jurusan=jurusan.slug):
                self.assertIsNotNone(jurusan.kaprodi)

        rpl = Jurusan.objects.get(slug="rekayasa-perangkat-lunak")
        self.assertEqual(rpl.kaprodi.nama, "Ahmad Fauzi, S.Kom.")

        ekskul_list = list(ektra.objects.all())
        self.assertEqual(len(ekskul_list), 8)
        for ekskul in ekskul_list:
            with self.subTest(ekskul=ekskul.title):
                self.assertIsNotNone(ekskul.pembina)

        struktur_list = list(StrukturSekolah.objects.select_related("guru"))
        self.assertTrue(struktur_list)
        for node in struktur_list:
            self.assertIsNotNone(node.guru)
        self.assertTrue(
            StrukturSekolah.objects.filter(
                guru__jabatan__iexact="Kepala Sekolah", induk=None
            ).exists()
        )
        self.assertTrue(
            StrukturSekolah.objects.filter(
                guru__nama="Ahmad Fauzi, S.Kom.", guru__jabatan="Ketua Program Keahlian RPL"
            ).exists()
        )

    def test_seed_dummy_email_staf_hanya_diisi_bila_kosong(self):
        call_command("seed_dummy", stdout=StringIO())
        fauzi = StaffDanGuru.objects.get(nama="Ahmad Fauzi, S.Kom.")
        dewi = StaffDanGuru.objects.get(nama="Dewi Kartika, S.E.")
        self.assertEqual(fauzi.email, "rpl@smknuruljadid.sch.id")
        self.assertEqual(dewi.email, "akuntansi@smknuruljadid.sch.id")

        fauzi.email = "pribadi@example.com"
        fauzi.save(update_fields=["email"])
        dewi.email = ""
        dewi.save(update_fields=["email"])

        call_command("seed_dummy", stdout=StringIO())

        fauzi.refresh_from_db()
        dewi.refresh_from_db()
        self.assertEqual(fauzi.email, "pribadi@example.com")
        self.assertEqual(dewi.email, "akuntansi@smknuruljadid.sch.id")

    def test_seed_dummy_idempoten(self):
        call_command("seed_dummy", stdout=StringIO())
        counts = {
            "staff": StaffDanGuru.objects.count(),
            "jurusan": Jurusan.objects.count(),
            "ektra": ektra.objects.count(),
            "struktur": StrukturSekolah.objects.count(),
            "mapel": MataPelajaran.objects.count(),
        }

        call_command("seed_dummy", stdout=StringIO())

        self.assertEqual(
            counts,
            {
                "staff": StaffDanGuru.objects.count(),
                "jurusan": Jurusan.objects.count(),
                "ektra": ektra.objects.count(),
                "struktur": StrukturSekolah.objects.count(),
                "mapel": MataPelajaran.objects.count(),
            },
        )

    def test_seed_struktur_dummy_mengisi_kaprodi_staf_lama_dan_baru(self):
        rpl = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            slug="rekayasa-perangkat-lunak",
        )
        tkj = Jurusan.objects.create(
            nama="Teknik Komputer dan Jaringan",
            kode_jurusan="TKJ",
            slug="teknik-komputer-jaringan",
        )
        lama = StaffDanGuru.objects.create(
            nama="Ahmad Fauzi, S.Kom.",
            jabatan="Guru Mata Pelajaran",
            pendidikan="S1 Teknik Informatika",
            deskripsi="",
        )

        call_command("seed_struktur_dummy", stdout=StringIO())

        rpl.refresh_from_db()
        tkj.refresh_from_db()
        self.assertEqual(rpl.kaprodi_id, lama.pk)
        self.assertIsNotNone(tkj.kaprodi)
        self.assertEqual(tkj.kaprodi.nama, "Bambang Hermawan, S.T.")
        self.assertEqual(tkj.kaprodi.jabatan, "Ketua Program Keahlian TKJ")
        self.assertTrue(
            StrukturSekolah.objects.filter(guru=rpl.kaprodi).exists()
        )
        self.assertTrue(
            StrukturSekolah.objects.filter(guru=tkj.kaprodi).exists()
        )

    def test_seed_struktur_dummy_idempoten(self):
        for slug, kode, nama in (
            ("rekayasa-perangkat-lunak", "RPL", "Rekayasa Perangkat Lunak"),
            ("teknik-komputer-jaringan", "TKJ", "Teknik Komputer dan Jaringan"),
        ):
            Jurusan.objects.create(nama=nama, kode_jurusan=kode, slug=slug)

        call_command("seed_struktur_dummy", stdout=StringIO())
        counts = {
            "staff": StaffDanGuru.objects.count(),
            "struktur": StrukturSekolah.objects.count(),
            "mapel": MataPelajaran.objects.count(),
        }

        call_command("seed_struktur_dummy", stdout=StringIO())

        self.assertEqual(
            counts,
            {
                "staff": StaffDanGuru.objects.count(),
                "struktur": StrukturSekolah.objects.count(),
                "mapel": MataPelajaran.objects.count(),
            },
        )
