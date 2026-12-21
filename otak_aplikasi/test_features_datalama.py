import shutil
import tempfile
from datetime import date

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import (
    FasilitasLab,
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Layanan,
    MitraIndustri,
    PeralatanLab,
    Siswa,
    VisiMisi,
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
        self.visi_misi = VisiMisi.objects.create(
            kalimat=(
                "Visi\r\n"
                "Menjadi sekolah unggul berkarakter pesantren.\r\n"
                "Misi\r\n"
                "1. Menyelenggarakan pendidikan bermutu.\r\n"
                "2. Membentuk karakter siswa.\r\n"
            )
        )
        self.identitas = IdentitasSekolah.objects.create(
            nama="SMK Nurul Jadid",
            npsn="20512345",
            status_akreditasi="A",
            tahun_berdiri="2005",
        )
        self.siswa_lulus = Siswa.objects.create(
            nama="Ahmad Fauzi",
            nisn="1234567890",
            tanggal_lahir=date(2008, 1, 1),
            status_kelulusan=Siswa.Status.LULUS,
            keterangan="Selamat, Anda dinyatakan lulus.",
            pdf_skl=SimpleUploadedFile("skl-ahmad.pdf", b"%PDF-1.4\n%test", content_type="application/pdf"),
        )
        self.siswa_tidak_lulus = Siswa.objects.create(
            nama="Siti Aminah",
            nisn="9999999999",
            tanggal_lahir=date(2008, 2, 2),
            status_kelulusan=Siswa.Status.TIDAK_LULUS,
            keterangan="Belum memenuhi syarat kelulusan.",
        )

    def test_beranda_menampilkan_layanan_dan_kata_alumni(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Fasilitas Lengkap")
        self.assertContains(response, "fas fa-laptop")
        self.assertContains(response, "Rahmad Hidayatullah")
        self.assertContains(response, "Terima kasih SMK Nurul Jadid atas pengalaman berharga.")
        self.assertContains(response, "SMK Nurul Jadid")
        self.assertContains(response, "Menjadi sekolah unggul berkarakter pesantren.")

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

    def test_navbar_menampilkan_link_cek_kelulusan(self):
        response = self.client.get(reverse("home"))

        self.assertContains(response, reverse("kelulusan"))
        self.assertContains(response, "Cek Kelulusan")

    def test_profil_menampilkan_visi_dan_identitas_tanpa_kalimat_lama(self):
        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Kalimat profil lama yang tidak ditampilkan.")
        self.assertContains(response, "Menjadi sekolah unggul berkarakter pesantren.")
        self.assertContains(response, "Menyelenggarakan pendidikan bermutu.")
        self.assertContains(response, "Membentuk karakter siswa.")
        self.assertContains(response, "20512345")

    def test_profil_fallback_ke_teks_lama_bila_kosong(self):
        VisiMisi.objects.all().delete()

        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Menjadi SMK Pusat Keunggulan")
        self.assertContains(response, "Menyelenggarakan pendidikan kejuruan")

    def test_kelulusan_tanpa_query_menampilkan_empty_state(self):
        response = self.client.get(reverse("kelulusan"))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["sudah_mencari"])
        self.assertEqual(list(response.context["hasil_list"]), [])
        self.assertContains(response, "Masukkan nama atau NISN siswa")

    def test_kelulusan_cari_berdasarkan_nama(self):
        response = self.client.get(reverse("kelulusan"), {"q": "Ahmad"})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["sudah_mencari"])
        self.assertEqual(response.context["query"], "Ahmad")
        self.assertEqual([siswa.id for siswa in response.context["hasil_list"]], [self.siswa_lulus.id])
        self.assertContains(response, "Ahmad Fauzi")
        self.assertContains(response, "1234567890")
        self.assertContains(response, "LULUS")
        self.assertContains(response, "Selamat, Anda dinyatakan lulus.")

    def test_kelulusan_cari_berdasarkan_nisn(self):
        response = self.client.get(reverse("kelulusan"), {"q": "9999999999"})

        self.assertEqual([siswa.id for siswa in response.context["hasil_list"]], [self.siswa_tidak_lulus.id])
        self.assertContains(response, "Siti Aminah")
        self.assertContains(response, "TIDAK LULUS")
        self.assertContains(response, "Belum memenuhi syarat kelulusan.")

    def test_kelulusan_link_pdf_hanya_bila_file_ada(self):
        dengan_pdf = self.client.get(reverse("kelulusan"), {"q": "Ahmad"})
        self.assertContains(dengan_pdf, self.siswa_lulus.pdf_skl.url)
        self.assertContains(dengan_pdf, "Unduh PDF SKL")

        tanpa_pdf = self.client.get(reverse("kelulusan"), {"q": "Siti"})
        self.assertNotContains(tanpa_pdf, "Unduh PDF SKL")
        self.assertNotContains(tanpa_pdf, ".pdf")

    def test_kelulusan_tidak_ditemukan(self):
        response = self.client.get(reverse("kelulusan"), {"q": "Tidak Ada Siswa"})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["sudah_mencari"])
        self.assertEqual(list(response.context["hasil_list"]), [])
        self.assertContains(response, "Data siswa tidak ditemukan")
