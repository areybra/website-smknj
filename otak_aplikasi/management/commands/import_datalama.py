"""
Import data dari dump SQL Laravel lama ke skema Django SMK Nurul Jadid.

Jalankan:
    python manage.py import_datalama
    python manage.py import_datalama --dump /path/ke/dump.sql --dry-run
"""
import re
from datetime import date, datetime
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.html import escape

from otak_aplikasi.data_lab import LAB_PER_JURUSAN
from otak_aplikasi.models import (
    FasilitasJurusan,
    FasilitasLab,
    FilePengumuman,
    GaleriFoto,
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Kompetensi,
    Layanan,
    MataPelajaran,
    MitraIndustri,
    Pengumuman,
    PeralatanLab,
    ProfilSekolah,
    ProspekKarir,
    SchoolStatistics,
    Sertifikasi,
    Siswa,
    StaffDanGuru,
    StrukturSekolah,
    TestimoniAlumni,
    VisiMisi,
    categoryPengumuman,
    ektra,
    ektraCategory,
    news,
    newsCategory,
)

REQUIRED_TABLES = (
    "berita",
    "program_keahlian",
    "layanan",
    "identitas_sekolah",
    "visi_misi",
    "kata_alumni",
    "kepala_sekolah",
    "siswa",
)

DELETE_ORDER = (
    FilePengumuman,
    Pengumuman,
    categoryPengumuman,
    PeralatanLab,
    FasilitasLab,
    TestimoniAlumni,
    Sertifikasi,
    MitraIndustri,
    ProspekKarir,
    Kompetensi,
    FasilitasJurusan,
    GaleriFoto,
    StrukturSekolah,
    StaffDanGuru,
    ektra,
    ektraCategory,
    Jurusan,
    news,
    newsCategory,
    MataPelajaran,
    SchoolStatistics,
    Layanan,
    IdentitasSekolah,
    ProfilSekolah,
    VisiMisi,
    KataAlumni,
    Siswa,
)

INSERT_RE = re.compile(
    r"^INSERT\s+INTO\s+(?:`(?P<quoted>[^`]+)`|(?P<plain>[A-Za-z0-9_]+))"
    r"\s*(?:\((?P<columns>[^)]*)\))?\s*VALUES\s*",
    re.IGNORECASE | re.DOTALL,
)

MYSQL_ESCAPES = {
    "0": "\0",
    "b": "\b",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "Z": "\x1a",
    "\\": "\\",
    "'": "'",
    '"': '"',
}


def iter_statements(sql):
    """Pecah dump menjadi statement SQL, menghormati string/komentar."""
    buffer = []
    index = 0
    length = len(sql)

    while index < length:
        char = sql[index]

        if char == "'":
            start = index
            index += 1
            while index < length:
                current = sql[index]
                if current == "\\":
                    index += 2
                    continue
                if current == "'":
                    if index + 1 < length and sql[index + 1] == "'":
                        index += 2
                        continue
                    index += 1
                    break
                index += 1
            buffer.append(sql[start:index])
            continue

        if char == "`":
            end = sql.find("`", index + 1)
            if end == -1:
                buffer.append(sql[index:])
                break
            buffer.append(sql[index:end + 1])
            index = end + 1
            continue

        if char == "-" and sql.startswith("--", index):
            end = sql.find("\n", index)
            if end == -1:
                break
            index = end + 1
            continue

        if char == "#":
            end = sql.find("\n", index)
            if end == -1:
                break
            index = end + 1
            continue

        if char == "/" and sql.startswith("/*", index):
            end = sql.find("*/", index + 2)
            if end == -1:
                break
            index = end + 2
            continue

        if char == ";":
            statement = "".join(buffer).strip()
            if statement:
                yield statement
            buffer = []
            index += 1
            continue

        buffer.append(char)
        index += 1

    statement = "".join(buffer).strip()
    if statement:
        yield statement


def parse_value(text, index):
    """Baca satu nilai MySQL: string, NULL, angka, atau token literal."""
    length = len(text)
    while index < length and text[index].isspace():
        index += 1
    if index >= length:
        raise ValueError("nilai SQL terpotong")

    if text[index] == "'":
        index += 1
        chars = []
        while index < length:
            char = text[index]
            if char == "\\":
                if index + 1 >= length:
                    raise ValueError("escape string SQL terpotong")
                chars.append(MYSQL_ESCAPES.get(text[index + 1], text[index + 1]))
                index += 2
                continue
            if char == "'":
                if index + 1 < length and text[index + 1] == "'":
                    chars.append("'")
                    index += 2
                    continue
                return "".join(chars), index + 1
            chars.append(char)
            index += 1
        raise ValueError("string SQL tidak ditutup")

    if text[index:index + 4].upper() == "NULL" and (
        index + 4 >= length
        or text[index + 4] in ",)"
        or text[index + 4].isspace()
    ):
        return None, index + 4

    end = index
    while end < length and text[end] not in ",)":
        end += 1
    token = text[index:end].strip()
    if not token:
        raise ValueError("nilai SQL kosong")
    if re.fullmatch(r"-?\d+", token):
        return int(token), end
    return token, end


def parse_rows(text):
    """Baca daftar tuple VALUES (...) , (...)."""
    rows = []
    index = 0
    length = len(text)

    while True:
        while index < length and (text[index].isspace() or text[index] == ","):
            index += 1
        if index >= length:
            break
        if text[index] != "(":
            raise ValueError(f"diharapkan '(' pada posisi {index}")

        index += 1
        row = []
        while True:
            while index < length and text[index].isspace():
                index += 1
            if index >= length:
                raise ValueError("tuple VALUES terpotong")
            if text[index] == ")":
                index += 1
                break

            value, index = parse_value(text, index)
            row.append(value)

            while index < length and text[index].isspace():
                index += 1
            if index >= length:
                raise ValueError("tuple VALUES terpotong")
            if text[index] == ",":
                index += 1
                continue
            if text[index] == ")":
                index += 1
                break
            raise ValueError(f"pemisah nilai tidak dikenal pada posisi {index}")

        rows.append(row)
        while index < length and text[index].isspace():
            index += 1
        if index >= length or text[index] == ";":
            break
        if text[index] == ",":
            index += 1
            continue
        raise ValueError(f"pemisah baris tidak dikenal pada posisi {index}")

    return rows


def parse_dump(path):
    """Kembalikan dict nama tabel -> list baris (dict kolom -> nilai)."""
    sql = Path(path).read_text(encoding="utf-8-sig")
    tables = {}

    for statement in iter_statements(sql):
        match = INSERT_RE.match(statement)
        if not match:
            continue

        table = match.group("quoted") or match.group("plain")
        columns = re.findall(r"`([^`]+)`", match.group("columns") or "")
        raw_rows = parse_rows(statement[match.end():])

        records = []
        for row in raw_rows:
            if columns:
                if len(row) != len(columns):
                    raise ValueError(
                        f"jumlah kolom tabel {table} tidak cocok: "
                        f"{len(row)} nilai untuk {len(columns)} kolom"
                    )
                records.append(dict(zip(columns, row)))
            else:
                records.append(row)

        tables.setdefault(table, []).extend(records)

    return tables


def as_text(value):
    return "" if value is None else str(value)


def as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_timestamp(value):
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    if not value or value.startswith("0000-00-00"):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(value, fmt)
            break
        except ValueError:
            continue
    else:
        return None
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def parse_date(value):
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    if not value or value.startswith("0000-00-00"):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def paragraphs(value):
    """Ubah teks lama menjadi paragraf HTML yang aman."""
    if not value:
        return ""
    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    return "".join(f"<p>{escape(line)}</p>" for line in lines if line)


def multiline_lines(value):
    if not value:
        return []
    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    return [line.strip() for line in text.split("\n") if line.strip()]


def split_label(line):
    if ":" in line:
        label, detail = line.split(":", 1)
        return label.strip(), detail.strip()
    return line.strip(), ""


class Command(BaseCommand):
    help = "Impor data lama Laravel dari dump SQL ke database Django."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dump",
            default=str(Path(settings.BASE_DIR) / "datalama" / "smkf7622_new_website.sql"),
            help="Path file dump SQL (default: datalama/smkf7622_new_website.sql).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validasi dump dan cetak jumlah baris tanpa menulis database.",
        )

    def handle(self, *args, **options):
        dump_path = Path(options["dump"]).expanduser()
        if not dump_path.is_file():
            raise CommandError(f"File dump tidak ditemukan: {dump_path}")

        try:
            tables = parse_dump(dump_path)
        except (OSError, UnicodeError, ValueError) as exc:
            raise CommandError(f"Gagal membaca dump {dump_path}: {exc}") from exc

        missing = [table for table in REQUIRED_TABLES if table not in tables]
        if missing:
            raise CommandError(
                "Tabel tidak ditemukan dalam dump: " + ", ".join(missing)
            )

        if options["dry_run"]:
            self.stdout.write(f"Dry-run: {dump_path}")
            for table in REQUIRED_TABLES:
                self.stdout.write(f"{table}: {len(tables[table])} baris")
            self.stdout.write(self.style.SUCCESS("Dry-run selesai, database tidak diubah."))
            return

        with transaction.atomic():
            self._clear_content()
            self._import_data(tables)

        cache.clear()
        self.stdout.write(
            self.style.SUCCESS(
                "Import selesai: "
                + ", ".join(f"{table}={len(tables[table])}" for table in REQUIRED_TABLES)
            )
        )

    def _clear_content(self):
        for model in DELETE_ORDER:
            model.objects.all().delete()

    def _apply_timestamps(self, model, pk, row):
        values = {}
        created_at = parse_timestamp(row.get("created_at"))
        updated_at = parse_timestamp(row.get("updated_at"))
        if created_at is not None:
            values["created_at"] = created_at
        if updated_at is not None:
            values["updated_at"] = updated_at
        if values:
            model.objects.filter(pk=pk).update(**values)

    def _import_data(self, tables):
        self._import_berita(tables["berita"])
        self._import_program_keahlian(tables["program_keahlian"])
        self._import_labs()
        self._import_layanan(tables["layanan"])
        self._import_identitas(tables["identitas_sekolah"])
        self._import_visi_misi(tables["visi_misi"])
        self._import_kata_alumni(tables["kata_alumni"])
        self._import_kepala_sekolah(tables["kepala_sekolah"])
        self._import_siswa(tables["siswa"])

    def _import_berita(self, rows):
        categories = {}
        for row in rows:
            category_name = as_text(row.get("kategori")).strip() or "Umum"
            category = categories.get(category_name)
            if category is None:
                category, _ = newsCategory.objects.get_or_create(name=category_name)
                categories[category_name] = category

            berita = news.objects.create(
                title=as_text(row.get("judul")).strip() or "Tanpa Judul",
                content=paragraphs(row.get("kalimat")),
                image=None,
                view_count=as_int(row.get("akses")),
                category=category,
            )
            self._apply_timestamps(news, berita.pk, row)

    def _import_program_keahlian(self, rows):
        for row in rows:
            deskripsi = as_text(row.get("deskripsi"))
            jurusan = Jurusan.objects.create(
                nama=as_text(row.get("nama")),
                kode_jurusan=as_text(row.get("singkatan")),
                slug=as_text(row.get("slug")),
                deskripsi_singkat=deskripsi.strip(),
                deskripsi_lengkap=paragraphs(deskripsi),
                tujuan=as_text(row.get("tujuan")),
                gambar_utama=None,
                logo=None,
                kaprodi_foto=None,
            )
            self._apply_timestamps(Jurusan, jurusan.pk, row)

            for line in multiline_lines(row.get("kompetensi")):
                nama, detail = split_label(line)
                if not nama:
                    continue
                Kompetensi.objects.create(
                    jurusan=jurusan,
                    nama=nama,
                    deskripsi=detail,
                    tipe="Hard",
                )

            for line in multiline_lines(row.get("prospek_karir")):
                posisi, detail = split_label(line)
                if not posisi:
                    continue
                ProspekKarir.objects.create(
                    jurusan=jurusan,
                    posisi=posisi,
                    deskripsi=detail,
                    rata_gaji="",
                )

    def _import_layanan(self, rows):
        ordered = sorted(rows, key=lambda row: as_int(row.get("id")))
        for urutan, row in enumerate(ordered, start=1):
            layanan = Layanan.objects.create(
                icon=as_text(row.get("icon")),
                nama=as_text(row.get("nama")),
                deskripsi=as_text(row.get("deskripsi")),
                urutan=urutan,
            )
            self._apply_timestamps(Layanan, layanan.pk, row)

    def _import_identitas(self, rows):
        fields = (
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
        )
        for row in rows:
            identitas = IdentitasSekolah.objects.create(
                **{field: as_text(row.get(field)) for field in fields}
            )
            self._apply_timestamps(IdentitasSekolah, identitas.pk, row)

    def _import_labs(self):
        for jurusan in Jurusan.objects.all():
            data = LAB_PER_JURUSAN.get(jurusan.slug)
            if data is None:
                continue
            lab = FasilitasLab.objects.create(
                jurusan=jurusan,
                nama_lab=data["nama_lab"],
                deskripsi=data["deskripsi"],
                gambar=None,
                icon=data["icon"],
                warna_tema=data["warna_tema"],
            )
            for kategori, nama in data["peralatan"]:
                PeralatanLab.objects.create(
                    fasilitas_lab=lab,
                    nama_peralatan=nama,
                    kategori=kategori,
                )
            jurusan.lab_count = 1
            jurusan.save(update_fields=["lab_count"])

    def _import_visi_misi(self, rows):
        for row in rows:
            visi_misi = VisiMisi.objects.create(
                kalimat=as_text(row.get("kalimat")),
                foto=None,
            )
            self._apply_timestamps(VisiMisi, visi_misi.pk, row)

    def _import_kata_alumni(self, rows):
        for row in rows:
            alumni = KataAlumni.objects.create(
                nama=as_text(row.get("nama")),
                pekerjaan=as_text(row.get("pekerjaan")),
                pesan=as_text(row.get("pesan")),
                foto=None,
            )
            self._apply_timestamps(KataAlumni, alumni.pk, row)

    def _import_kepala_sekolah(self, rows):
        staff_rows = []
        for row in rows:
            staff = StaffDanGuru.objects.create(
                nama=as_text(row.get("nama")),
                jabatan="Kepala Sekolah",
                masa_jabatan=as_text(row.get("masa_jabatan")),
                deskripsi="",
                pendidikan="",
                image=None,
            )
            self._apply_timestamps(StaffDanGuru, staff.pk, row)
            staff_rows.append((staff, row))

        if staff_rows:
            staff, row = staff_rows[0]
            StrukturSekolah.objects.create(
                nama=as_text(row.get("nama")),
                jabatan="Kepala Sekolah",
                guru=staff,
                foto=None,
                induk=None,
                urutan=0,
                aktif=True,
            )

    def _import_siswa(self, rows):
        valid_status = {choice for choice, _ in Siswa.Status.choices}
        for row in rows:
            tanggal_lahir = parse_date(row.get("tanggal_lahir"))
            if tanggal_lahir is None:
                raise CommandError(
                    f"Tanggal lahir siswa tidak valid: {as_text(row.get('nama'))}"
                )

            status = as_text(row.get("status_kelulusan"))
            if status not in valid_status:
                status = Siswa.Status.LULUS

            siswa = Siswa.objects.create(
                nama=as_text(row.get("nama")),
                nisn=as_text(row.get("nisn")),
                tanggal_lahir=tanggal_lahir,
                status_kelulusan=status,
                pdf_skl=None,
                keterangan=as_text(row.get("keterangan")),
            )
            self._apply_timestamps(Siswa, siswa.pk, row)
