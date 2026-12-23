from django import forms
from django.contrib import admin
from django.db.models import Count

from .struktur import (
    delete_struktur_for_guru,
    get_jabatan_choices,
    sync_struktur_sekolah,
)

from .models import (
    FasilitasLab,
    FasilitasJurusan,
    FilePengumuman,
    FotoKegiatan,
    FotoTalent,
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
    StaffDanGuru,
    TestimoniAlumni,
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
    fields = ("nama", "website", "logo")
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


class BaseGaleriFotoForm(forms.ModelForm):
    fixed_jenis = None
    fixed_halaman = None
    fixed_section = None

    def clean(self):
        cleaned_data = super().clean()
        if self.fixed_jenis is not None:
            self.instance.jenis = self.fixed_jenis
        if self.fixed_halaman is not None:
            self.instance.halaman = self.fixed_halaman
        if self.fixed_section is not None:
            self.instance.section = self.fixed_section
        return cleaned_data


class FotoKegiatanAdminForm(BaseGaleriFotoForm):
    fixed_jenis = GaleriFoto.Jenis.KEGIATAN

    class Meta:
        model = FotoKegiatan
        fields = ("foto", "caption", "halaman", "section", "jurusan", "urutan")


class FotoTalentAdminForm(BaseGaleriFotoForm):
    fixed_jenis = GaleriFoto.Jenis.CUTOUT

    class Meta:
        model = FotoTalent
        fields = ("foto", "caption", "halaman", "jurusan", "urutan")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["urutan"].help_text = (
            "Beranda: urutan 0 untuk hero, urutan 1 dan seterusnya untuk CTA. "
            "Detail Jurusan: urutan menentukan slot talent 1 dan 2."
        )

    def clean(self):
        cleaned_data = super().clean()
        halaman = cleaned_data.get("halaman")
        urutan = cleaned_data.get("urutan")
        if halaman == GaleriFoto.Halaman.JURUSAN:
            self.instance.section = GaleriFoto.Section.HERO
        elif halaman == GaleriFoto.Halaman.BERANDA and urutan is not None:
            self.instance.section = (
                GaleriFoto.Section.HERO if urutan == 0 else GaleriFoto.Section.CTA
            )
        return cleaned_data


class FotoKegiatanInlineForm(BaseGaleriFotoForm):
    fixed_jenis = GaleriFoto.Jenis.KEGIATAN
    fixed_halaman = GaleriFoto.Halaman.JURUSAN
    fixed_section = GaleriFoto.Section.GALERI

    class Meta:
        model = FotoKegiatan
        fields = ("foto", "caption", "urutan")


class FotoTalentInlineForm(BaseGaleriFotoForm):
    fixed_jenis = GaleriFoto.Jenis.CUTOUT
    fixed_halaman = GaleriFoto.Halaman.JURUSAN
    fixed_section = GaleriFoto.Section.HERO

    class Meta:
        model = FotoTalent
        fields = ("foto", "caption", "urutan")


class BaseGaleriFotoInline(admin.TabularInline):
    extra = 0
    fields = ("foto", "caption", "urutan")
    fixed_jenis = None

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.filter(
            halaman=GaleriFoto.Halaman.JURUSAN,
            jenis=self.fixed_jenis,
        )


class FotoKegiatanInline(BaseGaleriFotoInline):
    model = FotoKegiatan
    form = FotoKegiatanInlineForm
    fixed_jenis = GaleriFoto.Jenis.KEGIATAN
    verbose_name = "Foto kegiatan"
    verbose_name_plural = "Foto kegiatan"


class FotoTalentInline(BaseGaleriFotoInline):
    model = FotoTalent
    form = FotoTalentInlineForm
    fixed_jenis = GaleriFoto.Jenis.CUTOUT
    verbose_name = "Foto talent"
    verbose_name_plural = "Foto talent"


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
    list_display = ("nama", "jurusan", "website", "logo")
    list_filter = ("jurusan",)
    search_fields = ("nama", "website", "jurusan__nama")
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
        FotoKegiatanInline,
        FotoTalentInline,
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


class BaseGaleriFotoAdmin(admin.ModelAdmin):
    fixed_jenis = None
    fields = ("foto", "caption", "halaman", "section", "jurusan", "urutan", "created_at")
    list_display = ("caption", "halaman", "section", "jurusan", "urutan")
    list_filter = ("halaman", "section", "jurusan")
    list_editable = ("urutan",)
    search_fields = ("caption", "jurusan__nama")
    list_select_related = ("jurusan",)
    autocomplete_fields = ("jurusan",)
    readonly_fields = ("created_at",)
    ordering = ("halaman", "section", "urutan", "id")

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.filter(jenis=self.fixed_jenis)

    def save_model(self, request, obj, form, change):
        obj.jenis = self.fixed_jenis
        super().save_model(request, obj, form, change)


@admin.register(FotoKegiatan)
class FotoKegiatanAdmin(BaseGaleriFotoAdmin):
    form = FotoKegiatanAdminForm
    fixed_jenis = GaleriFoto.Jenis.KEGIATAN


@admin.register(FotoTalent)
class FotoTalentAdmin(BaseGaleriFotoAdmin):
    form = FotoTalentAdminForm
    fixed_jenis = GaleriFoto.Jenis.CUTOUT
    fields = ("foto", "caption", "halaman", "jurusan", "urutan", "created_at")
    list_display = ("caption", "halaman", "jurusan", "urutan")
    list_filter = ("halaman", "jurusan")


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


class StaffDanGuruAdminForm(forms.ModelForm):
    jabatan = forms.ChoiceField(
        label="Jabatan",
        help_text=(
            "Jabatan struktural otomatis ditampilkan pada bagan Struktur Sekolah."
        ),
    )

    class Meta:
        model = StaffDanGuru
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current = getattr(self.instance, "jabatan", None)
        self.fields["jabatan"].choices = get_jabatan_choices(current)


@admin.register(StaffDanGuru)
class StaffDanGuruAdmin(admin.ModelAdmin):
    form = StaffDanGuruAdminForm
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

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        sync_struktur_sekolah()

    def delete_model(self, request, obj):
        delete_struktur_for_guru(obj)
        super().delete_model(request, obj)
        sync_struktur_sekolah()

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            delete_struktur_for_guru(obj)
        super().delete_queryset(request, queryset)
        sync_struktur_sekolah()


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
