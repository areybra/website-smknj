from django.contrib import admin
from django.db.models import Count

from .models import (
    FasilitasLab,
    FasilitasJurusan,
    FilePengumuman,
    GaleriFoto,
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Kompetensi,
    KontakSosial,
    Layanan,
    MataPelajaran,
    MitraIndustri,
    PeralatanLab,
    Pengumuman,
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

admin.site.site_header = "Administrasi SMK Nurul Jadid"
admin.site.site_title = "Admin SMK Nurul Jadid"
admin.site.index_title = "Dashboard Administrasi"


class KompetensiInline(admin.TabularInline):
    model = Kompetensi
    extra = 1


class MitraIndustriInline(admin.TabularInline):
    model = MitraIndustri
    fields = ("nama", "logo")
    extra = 1


class ProspekKarirInline(admin.TabularInline):
    model = ProspekKarir
    extra = 1


class FasilitasJurusanInline(admin.TabularInline):
    model = FasilitasJurusan
    extra = 1


class TestimoniAlumniInline(admin.TabularInline):
    model = TestimoniAlumni
    extra = 1


class SertifikasiInline(admin.TabularInline):
    model = Sertifikasi
    extra = 1


class GaleriFotoInline(admin.TabularInline):
    model = GaleriFoto
    extra = 0
    fields = ("foto", "jenis", "halaman", "section", "caption", "urutan")

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.filter(halaman=GaleriFoto.Halaman.JURUSAN)

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        base_fields = formset.form.base_fields
        base_fields["halaman"].initial = GaleriFoto.Halaman.JURUSAN
        base_fields["halaman"].choices = [
            (GaleriFoto.Halaman.JURUSAN, "Detail Jurusan")
        ]
        base_fields["section"].choices = [
            choice
            for choice in GaleriFoto.Section.choices
            if choice[0] in (GaleriFoto.Section.HERO, GaleriFoto.Section.GALERI)
        ]
        return formset


class FilePengumumanInline(admin.TabularInline):
    model = FilePengumuman
    extra = 1
    fields = (
        "file",
        "download_token",
        "uploaded_at",
        "download_count",
        "last_downloaded",
        "last_downloaded_by",
    )
    readonly_fields = (
        "download_token",
        "uploaded_at",
        "download_count",
        "last_downloaded",
        "last_downloaded_by",
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not request.user.is_superuser:
            queryset = queryset.filter(pengumuman__penting=True)
        return queryset


class PeralatanLabInline(admin.TabularInline):
    model = PeralatanLab
    fields = ("nama_peralatan", "kategori")
    extra = 1


@admin.register(newsCategory)
class NewsCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at", "updated_at")
    search_fields = ("name", "slug")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)


@admin.register(news)
class NewsAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "view_count", "created_at", "updated_at")
    list_filter = ("category", "created_at", "updated_at")
    search_fields = ("title", "content", "category__name")
    list_select_related = ("category",)
    readonly_fields = ("view_count", "created_at", "updated_at")
    autocomplete_fields = ("category",)
    ordering = ("-created_at",)
    fieldsets = (
        ("Konten", {"fields": ("title", "slug", "category", "content")}),
        ("Media", {"fields": ("image",)}),
        ("Statistik & Waktu", {"fields": ("view_count", "created_at", "updated_at")}),
    )


@admin.register(ektraCategory)
class EktraCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at", "updated_at")
    search_fields = ("name", "slug")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)


@admin.register(ektra)
class EktraAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "type_ektra",
        "hari",
        "jadwal",
        "siswa_aktif",
        "prestasi",
        "tahun",
    )
    list_filter = ("category", "type_ektra", "hari", "tahun")
    search_fields = ("title", "pembina", "lokasi", "content")
    list_select_related = ("category",)
    readonly_fields = ("view_count", "created_at", "updated_at")
    autocomplete_fields = ("category",)
    ordering = ("-tahun", "title")
    fieldsets = (
        (
            "Informasi",
            {"fields": ("title", "slug", "category", "type_ektra", "pembina", "lokasi")},
        ),
        ("Jadwal", {"fields": ("hari", "jadwal", "tahun")}),
        ("Konten", {"fields": ("content", "image", "video")}),
        (
            "Data",
            {
                "fields": (
                    "siswa_aktif",
                    "prestasi",
                    "view_count",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )


@admin.register(MitraIndustri)
class MitraIndustriAdmin(admin.ModelAdmin):
    list_display = ("nama", "jurusan", "logo")
    list_filter = ("jurusan",)
    search_fields = ("nama", "jurusan__nama")
    list_select_related = ("jurusan",)
    autocomplete_fields = ("jurusan",)
    ordering = ("nama",)


@admin.register(Jurusan)
class JurusanAdmin(admin.ModelAdmin):
    inlines = [
        ProspekKarirInline,
        FasilitasJurusanInline,
        TestimoniAlumniInline,
        SertifikasiInline,
        KompetensiInline,
        MitraIndustriInline,
        GaleriFotoInline,
    ]
    list_display = (
        "nama",
        "kode_jurusan",
        "kategori",
        "durasi",
        "jumlah_siswa",
        "guru_count",
        "lab_count",
        "kuota",
        "serapan_kerja",
    )
    list_filter = ("kategori", "durasi")
    search_fields = ("nama", "kode_jurusan", "deskripsi_lengkap", "kaprodi_nama")
    readonly_fields = ("guru_count", "lab_count", "created_at", "updated_at")
    ordering = ("nama",)
    fieldsets = (
        ("Identitas", {"fields": ("nama", "kode_jurusan", "slug", "kategori", "durasi")}),
        ("Deskripsi", {"fields": ("deskripsi_lengkap",)}),
        ("Media", {"fields": ("gambar_utama", "logo")}),
        (
            "Data Jurusan",
            {
                "fields": (
                    "jumlah_siswa",
                    "kuota",
                    "serapan_kerja",
                    "guru_count",
                    "lab_count",
                )
            },
        ),
        (
            "Kaprodi & Kontak",
            {
                "fields": (
                    "kaprodi_nama",
                    "kaprodi_email",
                    "kaprodi_foto",
                    "kontak",
                    "gedung",
                )
            },
        ),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.annotate(
            guru_total=Count("guru", distinct=True),
            lab_total=Count("laboratorium", distinct=True),
        )


@admin.register(GaleriFoto)
class GaleriFotoAdmin(admin.ModelAdmin):
    list_display = ("caption", "jenis", "halaman", "section", "jurusan", "urutan")
    list_filter = ("jenis", "halaman", "section", "jurusan")
    list_editable = ("urutan",)
    search_fields = ("caption", "jurusan__nama")
    list_select_related = ("jurusan",)
    autocomplete_fields = ("jurusan",)
    readonly_fields = ("created_at",)
    ordering = ("halaman", "section", "urutan", "id")


@admin.register(KontakSosial)
class KontakSosialAdmin(admin.ModelAdmin):
    list_display = ("nama", "posisi", "url", "aktif")
    list_editable = ("posisi", "aktif")
    list_filter = ("posisi", "aktif")
    search_fields = ("nama", "url")
    ordering = ("id",)


@admin.register(categoryPengumuman)
class CategoryPengumumanAdmin(admin.ModelAdmin):
    list_display = ("nama",)
    search_fields = ("nama",)
    ordering = ("nama",)


@admin.register(Pengumuman)
class PengumumanAdmin(admin.ModelAdmin):
    inlines = [FilePengumumanInline]
    list_display = (
        "judul",
        "category",
        "penting",
        "view_count",
        "created_at",
        "updated_at",
    )
    list_filter = ("category", "penting", "created_at", "updated_at")
    search_fields = ("judul", "deskripsi", "category__nama")
    list_select_related = ("category",)
    readonly_fields = ("view_count", "created_at", "updated_at")
    autocomplete_fields = ("category",)
    ordering = ("-created_at",)
    fieldsets = (
        (
            "Pengumuman",
            {"fields": ("judul", "slug", "category", "penting")},
        ),
        ("Isi", {"fields": ("deskripsi",)}),
        (
            "Statistik & Waktu",
            {"fields": ("view_count", "created_at", "updated_at")},
        ),
    )

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not request.user.is_superuser:
            queryset = queryset.filter(penting=True)
        return queryset


@admin.register(StaffDanGuru)
class StaffDanGuruAdmin(admin.ModelAdmin):
    list_display = (
        "nama",
        "jabatan",
        "pendidikan",
        "is_produktif",
        "created_at",
        "updated_at",
    )
    list_filter = (
        "pendidikan",
        "jabatan",
        "is_produktif",
        "jurusan",
        "created_at",
        "updated_at",
    )
    search_fields = ("nama", "pendidikan", "jabatan")
    filter_horizontal = ("mata_pelajaran", "jurusan")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    fieldsets = (
        (
            "Identitas",
            {
                "fields": (
                    "nama",
                    "jabatan",
                    "masa_jabatan",
                    "pendidikan",
                    "is_produktif",
                )
            },
        ),
        ("Pengajaran", {"fields": ("mata_pelajaran", "jurusan")}),
        ("Profil", {"fields": ("deskripsi", "image")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(StrukturSekolah)
class StrukturSekolahAdmin(admin.ModelAdmin):
    list_display = ("nama_tampil", "jabatan_tampil", "guru", "induk", "urutan", "aktif")
    list_editable = ("urutan", "aktif")
    list_filter = ("aktif",)
    search_fields = ("nama", "jabatan", "guru__nama", "guru__jabatan")
    autocomplete_fields = ("guru", "induk")
    list_select_related = ("guru", "induk")
    ordering = ("urutan", "id")
    fieldsets = (
        ("Jabatan", {"fields": ("nama", "jabatan", "guru", "induk")}),
        ("Tampilan", {"fields": ("foto", "urutan", "aktif")}),
    )


@admin.register(MataPelajaran)
class MataPelajaranAdmin(admin.ModelAdmin):
    list_display = ("nama",)
    search_fields = ("nama",)
    ordering = ("nama",)


@admin.register(FasilitasLab)
class FasilitasLabAdmin(admin.ModelAdmin):
    inlines = [PeralatanLabInline]
    list_display = ("nama_lab", "jurusan", "warna_tema", "created_at", "updated_at")
    list_filter = ("jurusan", "warna_tema", "created_at")
    search_fields = ("nama_lab", "deskripsi", "jurusan__nama")
    list_select_related = ("jurusan",)
    autocomplete_fields = ("jurusan",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    fieldsets = (
        ("Laboratorium", {"fields": ("jurusan", "nama_lab", "deskripsi")}),
        ("Tampilan", {"fields": ("gambar", "icon", "warna_tema")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(SchoolStatistics)
class SchoolStatisticsAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "total_siswa",
        "total_instruktur",
        "total_mitra",
        "is_active",
        "updated_at",
    )
    list_filter = ("is_active", "updated_at")
    readonly_fields = (
        "total_siswa",
        "total_instruktur",
        "total_mitra",
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)
    fieldsets = (
        (
            "Data Siswa",
            {
                "fields": ("total_siswa", "persentase_pertumbuhan_siswa", "progress_siswa"),
                "description": "Total siswa dihitung otomatis dari jumlah siswa di semua jurusan.",
            },
        ),
        (
            "Data Instruktur",
            {
                "fields": ("total_instruktur", "status_instruktur", "progress_instruktur"),
                "description": "Total instruktur dihitung otomatis dari guru unik yang terhubung ke jurusan.",
            },
        ),
        (
            "Data Mitra Industri",
            {
                "fields": ("total_mitra", "label_mitra"),
                "description": "Jumlah mitra dihitung otomatis dari data Mitra Industri.",
            },
        ),
        ("Status", {"fields": ("is_active", "video_url")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Layanan)
class LayananAdmin(admin.ModelAdmin):
    list_display = ("nama", "icon", "urutan")
    list_editable = ("urutan",)
    search_fields = ("nama", "deskripsi")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("urutan", "id")
    fieldsets = (
        ("Layanan", {"fields": ("nama", "icon", "deskripsi", "urutan")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(IdentitasSekolah)
class IdentitasSekolahAdmin(admin.ModelAdmin):
    list_display = ("nama", "npsn", "status_akreditasi", "kota", "updated_at")
    search_fields = ("nama", "npsn", "nsm", "kota")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Identitas",
            {
                "fields": (
                    "nama",
                    "tahun_berdiri",
                    "tahun_beroperasi",
                    "nsm",
                    "npsn",
                    "npwp",
                    "status_akreditasi",
                    "yayasan_penyelenggara",
                )
            },
        ),
        (
            "Kontak & Alamat",
            {
                "fields": (
                    "nomer_telepon",
                    "email",
                    "website",
                    "alamat",
                    "desa",
                    "kecamatan",
                    "kota",
                )
            },
        ),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(VisiMisi)
class VisiMisiAdmin(admin.ModelAdmin):
    list_display = ("__str__", "updated_at")
    search_fields = ("kalimat",)
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Visi & Misi",
            {
                "fields": ("kalimat",),
                "description": "Tulis dengan format Visi lalu Misi; setiap butir misi bisa bernomor.",
            },
        ),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(KataAlumni)
class KataAlumniAdmin(admin.ModelAdmin):
    list_display = ("nama", "pekerjaan", "created_at")
    search_fields = ("nama", "pekerjaan", "pesan")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("id",)
    fieldsets = (
        ("Alumni", {"fields": ("nama", "pekerjaan", "pesan", "foto")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Siswa)
class SiswaAdmin(admin.ModelAdmin):
    list_display = ("nama", "nisn", "tanggal_lahir", "status_kelulusan")
    search_fields = ("nama", "nisn")
    list_filter = ("status_kelulusan", "tanggal_lahir")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("nama", "id")
    fieldsets = (
        (
            "Data Siswa",
            {
                "fields": (
                    "nama",
                    "nisn",
                    "tanggal_lahir",
                    "status_kelulusan",
                    "pdf_skl",
                    "keterangan",
                )
            },
        ),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )
