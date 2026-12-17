from datetime import date, datetime
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from .models import (
    FasilitasLab,
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Kompetensi,
    KontakSosial,
    Layanan,
    PeralatanLab,
    ProfilSekolah,
    ProspekKarir,
    Siswa,
    StaffDanGuru,
    StrukturSekolah,
    VisiMisi,
    categoryPengumuman,
    news,
    newsCategory,
    Pengumuman,
)


SAMPLE_DUMP = r"""
CREATE TABLE `berita` (
  `id` int(10) UNSIGNED NOT NULL,
  `judul` longtext DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `kalimat` longtext DEFAULT NULL,
  `kategori` varchar(100) DEFAULT NULL,
  `akses` int(11) NOT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `berita` (`id`, `judul`, `foto`, `kalimat`, `kategori`, `akses`, `created_at`, `updated_at`) VALUES
(1, 'Judul Satu', 'images/berita/satu.jpg', 'Baris pertama.\r\n\r\nBaris <b>kedua</b> & aman.\r\nKutipan Dliya\'ul.', NULL, 12, '2024-05-28 01:26:20', '2024-06-04 03:46:05'),
(2, 'Judul Dua', NULL, 'Paragraf dua dengan
baris literal.', 'pendidikan', 3, NULL, NULL);

CREATE TABLE `program_keahlian` (
  `id` int(10) UNSIGNED NOT NULL,
  `nama` varchar(255) DEFAULT NULL,
  `singkatan` varchar(255) DEFAULT NULL,
  `slug` varchar(255) DEFAULT NULL,
  `deskripsi` text NOT NULL,
  `tujuan` text DEFAULT NULL,
  `kompetensi` text DEFAULT NULL,
  `prospek_karir` text DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `foto1` varchar(255) DEFAULT NULL,
  `foto2` varchar(255) DEFAULT NULL,
  `foto3` varchar(255) DEFAULT NULL,
  `foto4` varchar(255) DEFAULT NULL,
  `foto5` varchar(255) DEFAULT NULL,
  `foto6` varchar(255) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `program_keahlian` (`id`, `nama`, `singkatan`, `slug`, `deskripsi`, `tujuan`, `kompetensi`, `prospek_karir`, `foto`, `foto1`, `foto2`, `foto3`, `foto4`, `foto5`, `foto6`, `created_at`, `updated_at`) VALUES
(1, 'Rekayasa Perangkat Lunak', 'RPL', 'rekayasa-perangkat-lunak', 'Deskripsi <baru>.\r\n\r\nParagraf dua.', 'Tujuan satu.\r\nTujuan dua.', 'Web Dev : HTML & CSS\r\nMobile : Flutter', 'Web Developer : Membuat web.\r\nMobile Developer : Membuat aplikasi.', NULL, NULL, NULL, NULL, NULL, NULL, NULL, '2024-01-01 00:00:00', '2024-01-02 00:00:00');

CREATE TABLE `layanan` (
  `id` int(10) UNSIGNED NOT NULL,
  `icon` varchar(255) DEFAULT NULL,
  `nama` varchar(255) DEFAULT NULL,
  `deskripsi` varchar(255) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `layanan` (`id`, `icon`, `nama`, `deskripsi`, `created_at`, `updated_at`) VALUES
(2, 'fas fa-school', 'Layanan Dua', 'Deskripsi dua', '2024-01-01 00:00:00', '2024-01-02 00:00:00'),
(1, 'fas fa-laptop', 'Layanan Satu', 'Deskripsi satu', NULL, NULL);

CREATE TABLE `identitas_sekolah` (
  `id` int(10) UNSIGNED NOT NULL,
  `nama` varchar(255) DEFAULT NULL,
  `tahun_berdiri` varchar(255) DEFAULT NULL,
  `tahun_beroperasi` varchar(255) DEFAULT NULL,
  `nsm` varchar(255) DEFAULT NULL,
  `npsn` varchar(255) DEFAULT NULL,
  `npwp` varchar(255) DEFAULT NULL,
  `status_akreditasi` varchar(255) DEFAULT NULL,
  `yayasan_penyelenggara` varchar(255) DEFAULT NULL,
  `nomer_telepon` varchar(255) DEFAULT NULL,
  `email` varchar(255) DEFAULT NULL,
  `website` varchar(255) DEFAULT NULL,
  `alamat` varchar(255) DEFAULT NULL,
  `desa` varchar(255) DEFAULT NULL,
  `kecamatan` varchar(255) DEFAULT NULL,
  `kota` varchar(255) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `identitas_sekolah` (`id`, `nama`, `tahun_berdiri`, `tahun_beroperasi`, `nsm`, `npsn`, `npwp`, `status_akreditasi`, `yayasan_penyelenggara`, `nomer_telepon`, `email`, `website`, `alamat`, `desa`, `kecamatan`, `kota`, `created_at`, `updated_at`) VALUES
(1, 'SMK Nurul Jadid', '2005', '2008', '322052022001', '20553240', '01.915.650.4-625.005', 'B (90)', 'Yayasan Nurul Jadid', '+62-822-6468-2385', 'smknurja.paiton@gmail.com', 'www.smknj.sch.id', 'PO BOX.1 Ponpes Nurul Jadid Paiton Probolinggo 67291', 'Karanganyar', 'Paiton', 'Probolinggo - Jawa Timur', '2024-05-28 04:57:45', '2024-06-18 18:12:13');

CREATE TABLE `profil_sekolah` (
  `id` int(10) UNSIGNED NOT NULL,
  `kalimat` longtext DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `profil_sekolah` (`id`, `kalimat`, `foto`, `created_at`, `updated_at`) VALUES
(1, 'Profil sekolah dari data lama.', 'images/profil_sekolah/profil.jpg', '2024-05-29 05:17:50', '2024-06-04 03:37:34');

CREATE TABLE `visi_misi` (
  `id` int(10) UNSIGNED NOT NULL,
  `kalimat` longtext DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `visi_misi` (`id`, `kalimat`, `foto`, `created_at`, `updated_at`) VALUES
(1, 'Visi\r\nMenjadi sekolah unggul.\r\n\r\nMisi\r\n1. Misi satu.\r\n2. Misi dua.', 'images/visi_misi/visi.jpg', '2024-05-28 04:36:59', '2026-01-06 08:45:12');

CREATE TABLE `kata_alumni` (
  `id` int(10) UNSIGNED NOT NULL,
  `nama` varchar(255) DEFAULT NULL,
  `pekerjaan` varchar(255) DEFAULT NULL,
  `pesan` text DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `kata_alumni` (`id`, `nama`, `pekerjaan`, `pesan`, `foto`, `created_at`, `updated_at`) VALUES
(1, 'Alumni Satu', 'Developer', 'Pesan alumni satu.', 'images/alumni/satu.jpg', '2024-05-28 15:57:36', '2024-06-04 03:47:11'),
(2, 'Alumni Dua', 'Designer', 'Pesan alumni dua.', NULL, NULL, NULL);

CREATE TABLE `kepala_sekolah` (
  `id` int(10) UNSIGNED NOT NULL,
  `nama` varchar(255) DEFAULT NULL,
  `foto` varchar(255) NOT NULL,
  `masa_jabatan` varchar(255) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `kepala_sekolah` (`id`, `nama`, `foto`, `masa_jabatan`, `created_at`, `updated_at`) VALUES
(1, 'Kepala Sekolah Uji', 'images/kepala_sekolah/kepala.jpg', '2025', '2025-03-12 00:36:21', '2026-01-11 01:59:09');

CREATE TABLE `siswa` (
  `id` int(10) UNSIGNED NOT NULL,
  `nama` varchar(100) NOT NULL,
  `nisn` varchar(40) NOT NULL,
  `tanggal_lahir` date NOT NULL,
  `status_kelulusan` enum('LULUS','TIDAK LULUS') DEFAULT NULL,
  `pdf_skl` varchar(255) NOT NULL,
  `keterangan` text NOT NULL,
  `created_at` timestamp NULL DEFAULT NULL,
  `updated_at` timestamp NULL DEFAULT NULL
);

INSERT INTO `siswa` (`id`, `nama`, `nisn`, `tanggal_lahir`, `status_kelulusan`, `pdf_skl`, `keterangan`, `created_at`, `updated_at`) VALUES
(1, 'Siswa Satu', 'SMKNJ001', '2007-05-06', 'LULUS', 'rpl/satu.pdf', '', '2024-02-01 03:04:05', '2024-02-02 03:04:05'),
(2, 'Siswa Dua', 'SMKNJ002', '2007-06-07', 'TIDAK LULUS', 'rpl/dua.pdf', 'Hubungi <a href=\"https://wa.me/1\">wali</a>', '0000-00-00 00:00:00', NULL);
"""


class ImportDatalamaTests(TestCase):
    def setUp(self):
        self.tmpdir = TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.dump_path = Path(self.tmpdir.name) / "dump.sql"
        self.dump_path.write_text(SAMPLE_DUMP, encoding="utf-8")

    def run_import(self, **options):
        stdout = StringIO()
        call_command(
            "import_datalama",
            dump=str(self.dump_path),
            stdout=stdout,
            **options,
        )
        return stdout.getvalue()

    def test_dry_run_reports_counts_without_writing(self):
        category = newsCategory.objects.create(name="Dummy")
        news.objects.create(title="Dummy News", content="Isi", category=category)
        Siswa.objects.create(
            nama="Dummy Siswa",
            nisn="DUMMY",
            tanggal_lahir=date(2000, 1, 1),
        )

        output = self.run_import(dry_run=True)

        self.assertIn("berita: 2 baris", output)
        self.assertIn("program_keahlian: 1 baris", output)
        self.assertIn("siswa: 2 baris", output)
        self.assertEqual(news.objects.count(), 1)
        self.assertTrue(news.objects.filter(title="Dummy News").exists())
        self.assertEqual(Siswa.objects.count(), 1)
        self.assertFalse(Jurusan.objects.exists())

    def test_import_mempertahankan_kontak_sosial(self):
        kontak = KontakSosial.objects.create(
            nama="Sosial Uji",
            ikon="chat",
            url="https://example.com",
            posisi=KontakSosial.Posisi.ATAS,
        )

        self.run_import()

        self.assertTrue(KontakSosial.objects.filter(pk=kontak.pk).exists())

    def test_import_replaces_dummy_data_and_maps_fields(self):
        dummy_category = newsCategory.objects.create(name="Dummy")
        news.objects.create(
            title="Dummy News", content="Isi", category=dummy_category
        )
        dummy_jurusan = Jurusan.objects.create(
            nama="Dummy Jurusan", kode_jurusan="DMY"
        )
        StaffDanGuru.objects.create(
            nama="Dummy Guru",
            jabatan="Guru",
            deskripsi="",
            pendidikan="",
        )
        Layanan.objects.create(nama="Dummy Layanan")
        Siswa.objects.create(
            nama="Dummy Siswa",
            nisn="DUMMY",
            tanggal_lahir=date(2000, 1, 1),
        )
        dummy_pengumuman_category = categoryPengumuman.objects.create(
            nama="Dummy Pengumuman"
        )
        Pengumuman.objects.create(
            judul="Dummy Pengumuman",
            category=dummy_pengumuman_category,
        )

        self.run_import()

        self.assertFalse(news.objects.filter(title="Dummy News").exists())
        self.assertFalse(newsCategory.objects.filter(name="Dummy").exists())
        self.assertFalse(Jurusan.objects.filter(nama="Dummy Jurusan").exists())
        self.assertFalse(StaffDanGuru.objects.filter(nama="Dummy Guru").exists())
        self.assertFalse(Layanan.objects.filter(nama="Dummy Layanan").exists())
        self.assertFalse(Siswa.objects.filter(nama="Dummy Siswa").exists())
        self.assertFalse(Pengumuman.objects.exists())
        self.assertFalse(categoryPengumuman.objects.exists())
        self.assertFalse(Jurusan.objects.filter(pk=dummy_jurusan.pk).exists())

        self.assertEqual(news.objects.count(), 2)
        self.assertEqual(newsCategory.objects.count(), 2)
        self.assertEqual(Jurusan.objects.count(), 1)
        self.assertEqual(Kompetensi.objects.count(), 2)
        self.assertEqual(ProspekKarir.objects.count(), 2)
        self.assertEqual(Layanan.objects.count(), 2)
        self.assertEqual(IdentitasSekolah.objects.count(), 1)
        self.assertEqual(ProfilSekolah.objects.count(), 0)
        self.assertEqual(FasilitasLab.objects.count(), 1)
        self.assertEqual(PeralatanLab.objects.count(), 5)
        self.assertEqual(VisiMisi.objects.count(), 1)
        self.assertEqual(KataAlumni.objects.count(), 2)
        self.assertEqual(StaffDanGuru.objects.count(), 1)
        self.assertEqual(StrukturSekolah.objects.count(), 1)
        self.assertEqual(Siswa.objects.count(), 2)

        pertama = news.objects.get(title="Judul Satu")
        self.assertIn("<p>Baris pertama.</p>", pertama.content)
        self.assertIn("&lt;b&gt;kedua&lt;/b&gt;", pertama.content)
        self.assertIn("Dliya&#x27;ul", pertama.content)
        self.assertFalse(pertama.image)
        self.assertEqual(pertama.view_count, 12)
        self.assertEqual(pertama.category.name, "Umum")
        self.assertEqual(
            pertama.created_at,
            timezone.make_aware(datetime(2024, 5, 28, 1, 26, 20)),
        )
        self.assertEqual(
            pertama.updated_at,
            timezone.make_aware(datetime(2024, 6, 4, 3, 46, 5)),
        )
        self.assertTrue(pertama.slug)

        kedua = news.objects.get(title="Judul Dua")
        self.assertEqual(kedua.category.name, "pendidikan")
        self.assertIn("<p>baris literal.</p>", kedua.content)
        self.assertEqual(kedua.view_count, 3)

        jurusan = Jurusan.objects.get(slug="rekayasa-perangkat-lunak")
        self.assertEqual(jurusan.kode_jurusan, "RPL")
        self.assertIn("Deskripsi", jurusan.deskripsi_singkat)
        self.assertIn("<p>Deskripsi &lt;baru&gt;.</p>", jurusan.deskripsi_lengkap)
        self.assertEqual(jurusan.tujuan, "Tujuan satu.\r\nTujuan dua.")
        self.assertFalse(jurusan.gambar_utama)
        self.assertFalse(jurusan.logo)
        self.assertEqual(
            list(jurusan.kompetensi.values_list("nama", "deskripsi", "tipe")),
            [
                ("Web Dev", "HTML & CSS", "Hard"),
                ("Mobile", "Flutter", "Hard"),
            ],
        )
        self.assertEqual(
            list(jurusan.prospek_karir.values_list("posisi", "deskripsi", "rata_gaji")),
            [
                ("Web Developer", "Membuat web.", ""),
                ("Mobile Developer", "Membuat aplikasi.", ""),
            ],
        )
        self.assertEqual(
            jurusan.created_at,
            timezone.make_aware(datetime(2024, 1, 1, 0, 0, 0)),
        )

        self.assertEqual(
            list(Layanan.objects.values_list("nama", "icon", "urutan")),
            [
                ("Layanan Satu", "fas fa-laptop", 1),
                ("Layanan Dua", "fas fa-school", 2),
            ],
        )

        identitas = IdentitasSekolah.objects.get()
        self.assertEqual(identitas.nama, "SMK Nurul Jadid")
        self.assertEqual(identitas.npsn, "20553240")
        self.assertEqual(identitas.kota, "Probolinggo - Jawa Timur")

        lab = FasilitasLab.objects.get()
        self.assertEqual(lab.jurusan, jurusan)
        self.assertEqual(lab.nama_lab, "Lab Rekayasa Perangkat Lunak")
        self.assertEqual(lab.icon, "code")
        self.assertFalse(lab.gambar)
        jurusan.refresh_from_db()
        self.assertEqual(jurusan.lab_count, 1)
        self.assertEqual(lab.peralatan.count(), 5)

        visi = VisiMisi.objects.get()
        self.assertEqual(visi.visi_text, "Menjadi sekolah unggul.")
        self.assertEqual(visi.misi_items, ["Misi satu.", "Misi dua."])
        self.assertFalse(visi.foto)

        self.assertEqual(KataAlumni.objects.count(), 2)
        for alumni in KataAlumni.objects.all():
            self.assertFalse(alumni.foto)
        self.assertEqual(KataAlumni.objects.first().nama, "Alumni Satu")

        kepala = StaffDanGuru.objects.get()
        self.assertEqual(kepala.nama, "Kepala Sekolah Uji")
        self.assertEqual(kepala.jabatan, "Kepala Sekolah")
        self.assertEqual(kepala.masa_jabatan, "2025")
        self.assertEqual(kepala.deskripsi, "")
        self.assertEqual(kepala.pendidikan, "")
        self.assertFalse(kepala.image)

        struktur = StrukturSekolah.objects.get()
        self.assertEqual(struktur.nama, "Kepala Sekolah Uji")
        self.assertEqual(struktur.jabatan, "Kepala Sekolah")
        self.assertIsNone(struktur.induk)
        self.assertEqual(struktur.urutan, 0)
        self.assertTrue(struktur.aktif)
        self.assertFalse(struktur.foto)
        self.assertEqual(struktur.guru, kepala)

        siswa = Siswa.objects.get(nisn="SMKNJ001")
        self.assertEqual(siswa.nama, "Siswa Satu")
        self.assertEqual(siswa.tanggal_lahir, date(2007, 5, 6))
        self.assertEqual(siswa.status_kelulusan, "LULUS")
        self.assertFalse(siswa.pdf_skl)
        self.assertEqual(siswa.keterangan, "")
        self.assertEqual(
            siswa.created_at,
            timezone.make_aware(datetime(2024, 2, 1, 3, 4, 5)),
        )

        siswa_dua = Siswa.objects.get(nisn="SMKNJ002")
        self.assertEqual(siswa_dua.status_kelulusan, "TIDAK LULUS")
        self.assertIn('href="https://wa.me/1"', siswa_dua.keterangan)
        self.assertIsNotNone(siswa_dua.created_at)

    def test_import_is_idempotent(self):
        self.run_import()
        counts = {
            "news": news.objects.count(),
            "newsCategory": newsCategory.objects.count(),
            "Jurusan": Jurusan.objects.count(),
            "Kompetensi": Kompetensi.objects.count(),
            "ProspekKarir": ProspekKarir.objects.count(),
            "Layanan": Layanan.objects.count(),
            "IdentitasSekolah": IdentitasSekolah.objects.count(),
            "ProfilSekolah": ProfilSekolah.objects.count(),
            "FasilitasLab": FasilitasLab.objects.count(),
            "PeralatanLab": PeralatanLab.objects.count(),
            "VisiMisi": VisiMisi.objects.count(),
            "KataAlumni": KataAlumni.objects.count(),
            "StaffDanGuru": StaffDanGuru.objects.count(),
            "StrukturSekolah": StrukturSekolah.objects.count(),
            "Siswa": Siswa.objects.count(),
        }

        self.run_import()

        self.assertEqual(
            counts,
            {
                "news": news.objects.count(),
                "newsCategory": newsCategory.objects.count(),
                "Jurusan": Jurusan.objects.count(),
                "Kompetensi": Kompetensi.objects.count(),
                "ProspekKarir": ProspekKarir.objects.count(),
                "Layanan": Layanan.objects.count(),
                "IdentitasSekolah": IdentitasSekolah.objects.count(),
                "ProfilSekolah": ProfilSekolah.objects.count(),
                "FasilitasLab": FasilitasLab.objects.count(),
                "PeralatanLab": PeralatanLab.objects.count(),
                "VisiMisi": VisiMisi.objects.count(),
                "KataAlumni": KataAlumni.objects.count(),
                "StaffDanGuru": StaffDanGuru.objects.count(),
                "StrukturSekolah": StrukturSekolah.objects.count(),
                "Siswa": Siswa.objects.count(),
            },
        )
        self.assertEqual(news.objects.count(), 2)
        self.assertEqual(news.objects.values_list("slug", flat=True).distinct().count(), 2)

    def test_missing_dump_raises_command_error(self):
        missing = Path(self.tmpdir.name) / "tidak-ada.sql"

        with self.assertRaises(CommandError):
            call_command("import_datalama", dump=str(missing), stdout=StringIO())

    def test_missing_required_table_raises_command_error(self):
        broken_path = Path(self.tmpdir.name) / "broken.sql"
        broken = SAMPLE_DUMP.replace("`layanan`", "`layanan_lain`")
        broken_path.write_text(broken, encoding="utf-8")

        with self.assertRaisesMessage(CommandError, "layanan"):
            call_command(
                "import_datalama",
                dump=str(broken_path),
                stdout=StringIO(),
            )
