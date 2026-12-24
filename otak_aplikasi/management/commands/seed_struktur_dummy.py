"""
Seed data dummy struktur sekolah: Kepala Sekolah, Wakil Kepala Sekolah,
Ketua Program Keahlian, guru per mata pelajaran, dan Tata Usaha.

Idempoten: baris dicari lewat jabatan/induk atau nama, lalu dibuat jika belum
ada. Data yang sudah diisi lewat admin tidak ditimpa.

Jalankan:
    python manage.py seed_struktur_dummy
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from otak_aplikasi.models import (
    Jurusan,
    MataPelajaran,
    StaffDanGuru,
    StrukturSekolah,
)


KEPALA_SEKOLAH = {
    "nama": "Akhmad Iqbal Yuliansyah, S.E.",
    "jabatan": "Kepala Sekolah",
    "pendidikan": "S1 Ekonomi",
    "deskripsi": "Kepala Sekolah SMK Nurul Jadid.",
}

WAKA_DATA = [
    (
        "H. Ahmad Fauzi, S.Pd., M.M.",
        "Wakil Kepala Sekolah Bidang HUBIN",
        "S1 Pendidikan Bahasa Indonesia, S2 Manajemen Pendidikan",
        "Mengelola hubungan masyarakat, kerja sama industri, dan publikasi sekolah.",
        1,
    ),
    (
        "Drs. Moh. Syafi'i, M.Pd.",
        "Wakil Kepala Sekolah Bidang Kesiswaan",
        "S1 Pendidikan Pancasila dan Kewarganegaraan, S2 Manajemen Pendidikan",
        "Membina kedisiplinan, kegiatan ekstrakurikuler, dan pengembangan karakter siswa.",
        2,
    ),
    (
        "Ir. Bambang Setiawan, S.T.",
        "Wakil Kepala Sekolah Bidang Sarana Prasarana",
        "S1 Teknik Elektro",
        "Mengelola sarana, prasarana, dan laboratorium praktik sekolah.",
        3,
    ),
    (
        "Hj. Nurul Hidayah, S.Pd., M.Pd.",
        "Wakil Kepala Sekolah Bidang Kurikulum",
        "S1 Pendidikan Matematika, S2 Manajemen Pendidikan",
        "Mengelola kurikulum, jadwal pembelajaran, dan penjaminan mutu akademik.",
        4,
    ),
]

JURUSAN_SEED = [
    {
        "kunci": "rekayasa-perangkat-lunak",
        "kode": "RPL",
        "nama": "Rekayasa Perangkat Lunak",
        "kaprodi": (
            "Ahmad Fauzi, S.Kom.",
            "S1 Teknik Informatika",
            "Mengelola program keahlian Rekayasa Perangkat Lunak.",
        ),
        "mapel": [
            (
                "Pemrograman Web",
                [
                    ("Rizky Ramadhan, S.Kom.", "S1 Teknik Informatika"),
                    ("Dina Maulida, S.Kom.", "S1 Ilmu Komputer"),
                ],
            ),
            ("Basis Data", [("Fajar Nugroho, S.Kom.", "S1 Teknik Informatika")]),
            ("Pemrograman Mobile", [("Siti Aisyah, S.Kom.", "S1 Teknik Informatika")]),
            (
                "Proyek Kreatif dan Kewirausahaan",
                [("Achmad Fauzi, S.Kom.", "S1 Sistem Informasi")],
            ),
        ],
    },
    {
        "kunci": "teknik-komputer-jaringan",
        "kode": "TKJ",
        "nama": "Teknik Komputer dan Jaringan",
        "kaprodi": (
            "Bambang Hermawan, S.T.",
            "S1 Teknik Komputer",
            "Mengelola program keahlian Teknik Komputer dan Jaringan.",
        ),
        "mapel": [
            (
                "Jaringan Komputer",
                [
                    ("Bayu Prakoso, S.T.", "S1 Teknik Informatika"),
                    ("Nur Hidayat, S.T.", "S1 Teknik Komputer"),
                ],
            ),
            (
                "Administrasi Server",
                [("Andi Prasetyo, S.Kom.", "S1 Teknik Informatika")],
            ),
            ("Keamanan Jaringan", [("Wahyu Ramadhan, S.T.", "S1 Teknik Komputer")]),
            (
                "Teknologi Layanan Jaringan",
                [("Rendy Saputra, S.Kom.", "S1 Teknik Komputer")],
            ),
        ],
    },
    {
        "kunci": "desain-komunikasi-visual",
        "kode": "DKV",
        "nama": "Desain Komunikasi Visual",
        "kaprodi": (
            "Sekar Ayu Pramesti, S.Ds.",
            "S1 Desain Komunikasi Visual",
            "Mengelola program keahlian Desain Komunikasi Visual.",
        ),
        "mapel": [
            (
                "Desain Grafis",
                [
                    ("Rina Kartika, S.Ds.", "S1 Desain Komunikasi Visual"),
                    ("Yoga Pratama, S.Ds.", "S1 Desain Grafis"),
                ],
            ),
            ("Animasi 2D dan 3D", [("Dimas Saputra, S.Ds.", "S1 Animasi")]),
            ("Fotografi", [("Laras Ayuningtyas, S.Ds.", "S1 Fotografi")]),
            ("Videografi", [("Bagas Wicaksono, S.Ds.", "S1 Televisi dan Film")]),
        ],
    },
    {
        "kunci": "teknik-pembangkit-tenaga-listrik",
        "kode": "TPTL",
        "nama": "Teknik Pembangkit Tenaga Listrik",
        "kaprodi": (
            "Joko Purnomo, S.T.",
            "S1 Teknik Elektro",
            "Mengelola program keahlian Teknik Pembangkit Tenaga Listrik.",
        ),
        "mapel": [
            (
                "Instalasi Tenaga Listrik",
                [
                    ("Eko Susanto, S.T.", "S1 Teknik Elektro"),
                    ("Agus Salim, S.T.", "S1 Teknik Elektro"),
                ],
            ),
            ("Pembangkit Tenaga Listrik", [("Hendra Wijaya, S.T.", "S1 Teknik Elektro")]),
            ("Sistem Kontrol", [("Rudi Hartono, S.T.", "S1 Teknik Elektronika")]),
            (
                "Pemeliharaan Mesin Listrik",
                [("Arif Budiman, S.T.", "S1 Teknik Elektro")],
            ),
        ],
    },
    {
        "kunci": "desain-produksi-busana",
        "kode": "DPB",
        "nama": "Desain Produksi Busana",
        "kaprodi": (
            "Sri Wahyuni, S.Pd.",
            "S1 Pendidikan Tata Busana",
            "Mengelola program keahlian Desain Produksi Busana.",
        ),
        "mapel": [
            (
                "Desain Busana",
                [
                    ("Ratna Dewi, S.Pd.", "S1 Pendidikan Tata Busana"),
                    ("Dewi Lestari, S.Pd.", "S1 Pendidikan Tata Busana"),
                ],
            ),
            ("Pembuatan Pola", [("Nining Suryani, S.Pd.", "S1 Pendidikan Tata Busana")]),
            ("Teknik Menjahit", [("Fitri Handayani, S.Pd.", "S1 Pendidikan Tata Busana")]),
            (
                "Busana Kreatif",
                [("Yuni Astuti, S.Pd.", "S1 Pendidikan Tata Busana")],
            ),
        ],
    },
    {
        "kunci": "agribisnis-pengolahan-hasil-perikanan",
        "kode": "APHPi",
        "nama": "Agribisnis Pengolahan Hasil Perikanan",
        "kaprodi": (
            "Muhammad Rizal, S.Pi.",
            "S1 Teknologi Hasil Perikanan",
            "Mengelola program keahlian Agribisnis Pengolahan Hasil Perikanan.",
        ),
        "mapel": [
            (
                "Teknologi Pengolahan Hasil Perikanan",
                [
                    ("Irfan Hakim, S.Pi.", "S1 Teknologi Hasil Perikanan"),
                    ("Maya Sari, S.Pi.", "S1 Teknologi Hasil Perikanan"),
                ],
            ),
            ("Pengolahan Hasil Laut", [("Rahmat Hidayat, S.Pi.", "S1 Perikanan")]),
            (
                "Sanitasi dan Keselamatan Kerja",
                [("Lailatul Fitriyah, S.Pi.", "S1 Teknologi Hasil Perikanan")],
            ),
            ("Agribisnis Perikanan", [("Ayu Lestari, S.Pi.", "S1 Agribisnis Perikanan")]),
        ],
    },
]

GURU_UMUM_DATA = [
    (
        "Matematika",
        [
            ("Siti Nurhaliza, S.Pd.", "S1 Pendidikan Matematika"),
            ("Ahmad Fauzan, S.Pd.", "S1 Pendidikan Matematika"),
        ],
    ),
    (
        "Bahasa Indonesia",
        [("Dewi Anggraini, S.Pd.", "S1 Pendidikan Bahasa Indonesia")],
    ),
    (
        "Bahasa Inggris",
        [("Rizka Amelia, S.Pd.", "S1 Pendidikan Bahasa Inggris")],
    ),
    (
        "Pendidikan Agama Islam",
        [("Hasan Basri, S.Ag.", "S1 Pendidikan Agama Islam")],
    ),
    (
        "Pendidikan Jasmani, Olahraga, dan Kesehatan",
        [("Fajar Setiawan, S.Pd.", "S1 Pendidikan Jasmani")],
    ),
    (
        "Seni Budaya",
        [("Bagus Prakoso, S.Pd.", "S1 Pendidikan Seni")],
    ),
]

KEPALA_TU = (
    "Siti Aminah, S.P.",
    "Kepala Tata Usaha",
    "S1 Administrasi Pendidikan",
    "Mengelola administrasi umum, keuangan, dan ketenagaan sekolah.",
)

STAF_TU = [
    (
        "Nurul Hidayati, A.Md.",
        "Staf Tata Usaha Bidang Administrasi Umum",
        "D3 Administrasi Perkantoran",
        "Melayani administrasi surat menyurat dan arsip sekolah.",
        1,
    ),
    (
        "Dwi Cahyono, S.E.",
        "Staf Tata Usaha Bidang Keuangan",
        "S1 Akuntansi",
        "Mengelola pembukuan dan administrasi keuangan sekolah.",
        2,
    ),
    (
        "Rizki Maulana, S.Kom.",
        "Staf Tata Usaha Bidang Sarana dan Prasarana",
        "S1 Teknik Informatika",
        "Mendata inventaris sarana dan prasarana sekolah.",
        3,
    ),
]


class Command(BaseCommand):
    help = "Isi data dummy struktur sekolah (waka, kaprodi, guru per mapel, tata usaha)."

    def _fill_blank(self, obj, **fields):
        changed = False
        for field, value in fields.items():
            if not getattr(obj, field) and value:
                setattr(obj, field, value)
                changed = True
        if changed:
            obj.save()
        return obj

    def _ensure_guru(self, nama, jabatan, pendidikan, deskripsi):
        guru = StaffDanGuru.objects.filter(nama=nama).order_by("id").first()
        if guru is None:
            return StaffDanGuru.objects.create(
                nama=nama,
                jabatan=jabatan,
                pendidikan=pendidikan,
                deskripsi=deskripsi,
            )
        return self._fill_blank(
            guru,
            jabatan=jabatan,
            pendidikan=pendidikan,
            deskripsi=deskripsi,
        )

    def _ensure_node(self, *, nama, jabatan, induk, guru, urutan=0):
        node = (
            StrukturSekolah.objects.filter(jabatan=jabatan, induk=induk)
            .order_by("urutan", "id")
            .first()
        )
        if node is None:
            return StrukturSekolah.objects.create(
                nama=nama,
                jabatan=jabatan,
                induk=induk,
                guru=guru,
                urutan=urutan,
                aktif=True,
            )
        changed = False
        if guru is not None and not node.guru_id:
            node.guru = guru
            changed = True
        if not node.aktif:
            node.aktif = True
            changed = True
        if changed:
            node.save()
        return node

    def _find_jurusan(self, data):
        for lookup in (
            {"slug": data["kunci"]},
            {"kode_jurusan__iexact": data["kode"]},
            {"nama__iexact": data["nama"]},
        ):
            jurusan = Jurusan.objects.filter(**lookup).first()
            if jurusan is not None:
                return jurusan
        return None

    @transaction.atomic
    def handle(self, *args, **options):
        root = (
            StrukturSekolah.objects.filter(jabatan__iexact="Kepala Sekolah", aktif=True)
            .order_by("urutan", "id")
            .first()
        )
        if root is None:
            root = (
                StrukturSekolah.objects.filter(jabatan__iexact="Kepala Sekolah")
                .order_by("urutan", "id")
                .first()
            )

        kepala_guru = self._ensure_guru(
            KEPALA_SEKOLAH["nama"],
            KEPALA_SEKOLAH["jabatan"],
            KEPALA_SEKOLAH["pendidikan"],
            KEPALA_SEKOLAH["deskripsi"],
        )
        if root is None:
            root = StrukturSekolah.objects.create(
                nama=KEPALA_SEKOLAH["nama"],
                jabatan=KEPALA_SEKOLAH["jabatan"],
                guru=kepala_guru,
                urutan=0,
                aktif=True,
            )
        else:
            if not root.guru_id:
                root.guru = kepala_guru
                root.save(update_fields=["guru"])
            if root.guru:
                self._fill_blank(
                    root.guru,
                    pendidikan=KEPALA_SEKOLAH["pendidikan"],
                    deskripsi=KEPALA_SEKOLAH["deskripsi"],
                )

        created_guru = 0
        before_guru = StaffDanGuru.objects.count()
        for nama, jabatan, pendidikan, deskripsi, urutan in WAKA_DATA:
            guru = self._ensure_guru(nama, jabatan, pendidikan, deskripsi)
            self._ensure_node(
                nama=nama,
                jabatan=jabatan,
                induk=root,
                guru=guru,
                urutan=urutan,
            )

        kurikulum = (
            StrukturSekolah.objects.filter(
                induk=root,
                jabatan__istartswith="Wakil Kepala Sekolah Bidang Kurikulum",
            )
            .order_by("urutan", "id")
            .first()
        )
        if kurikulum is None:
            self.stdout.write(
                self.style.WARNING(
                    "Waka Kurikulum tidak ditemukan; kaprodi dilewati."
                )
            )
        else:
            for idx, data in enumerate(JURUSAN_SEED, start=1):
                jurusan = self._find_jurusan(data)
                if jurusan is None:
                    self.stdout.write(
                        self.style.WARNING(
                            f"Jurusan {data['nama']} tidak ditemukan; dilewati."
                        )
                    )
                    continue

                nama_kaprodi, pendidikan_kaprodi, deskripsi_kaprodi = data["kaprodi"]
                jabatan_kaprodi = f"Ketua Program Keahlian {data['kode']}"
                kaprodi_guru = self._ensure_guru(
                    nama_kaprodi,
                    jabatan_kaprodi,
                    pendidikan_kaprodi,
                    deskripsi_kaprodi,
                )
                kaprodi_guru.jurusan.add(jurusan)
                kaprodi_guru.is_produktif = False
                kaprodi_guru.save(update_fields=["is_produktif"])
                self._ensure_node(
                    nama=nama_kaprodi,
                    jabatan=jabatan_kaprodi,
                    induk=kurikulum,
                    guru=kaprodi_guru,
                    urutan=idx,
                )

                for nama_mapel, daftar_guru in data["mapel"]:
                    mapel, _ = MataPelajaran.objects.get_or_create(nama=nama_mapel)
                    for nama_guru, pendidikan_guru in daftar_guru:
                        guru = self._ensure_guru(
                            nama_guru,
                            "Guru Mata Pelajaran",
                            pendidikan_guru,
                            f"Guru mata pelajaran {nama_mapel} program keahlian {data['nama']}.",
                        )
                        guru.mata_pelajaran.add(mapel)
                        guru.jurusan.add(jurusan)
                        if not guru.is_produktif:
                            guru.is_produktif = True
                            guru.save(update_fields=["is_produktif"])

        for nama_mapel, daftar_guru in GURU_UMUM_DATA:
            mapel, _ = MataPelajaran.objects.get_or_create(nama=nama_mapel)
            for nama_guru, pendidikan_guru in daftar_guru:
                guru = self._ensure_guru(
                    nama_guru,
                    "Guru Mata Pelajaran",
                    pendidikan_guru,
                    f"Guru mata pelajaran {nama_mapel}.",
                )
                guru.mata_pelajaran.add(mapel)

        kepala_tu_guru = self._ensure_guru(
            KEPALA_TU[0], KEPALA_TU[1], KEPALA_TU[2], KEPALA_TU[3]
        )
        tu_root = self._ensure_node(
            nama=KEPALA_TU[0],
            jabatan=KEPALA_TU[1],
            induk=root,
            guru=kepala_tu_guru,
            urutan=5,
        )
        for nama, jabatan, pendidikan, deskripsi, urutan in STAF_TU:
            guru = self._ensure_guru(nama, jabatan, pendidikan, deskripsi)
            self._ensure_node(
                nama=nama,
                jabatan=jabatan,
                induk=tu_root,
                guru=guru,
                urutan=urutan,
            )

        created_guru = StaffDanGuru.objects.count() - before_guru
        self.stdout.write(
            self.style.SUCCESS(
                "Seed struktur selesai: "
                f"{StrukturSekolah.objects.count()} jabatan, "
                f"{StaffDanGuru.objects.count()} guru/staff "
                f"({created_guru} baru), "
                f"{MataPelajaran.objects.count()} mata pelajaran."
            )
        )
