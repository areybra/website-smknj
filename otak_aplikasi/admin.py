from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminFileWidget
from django.db import models
from django.db.models import Count
from django.utils.html import format_html

from .struktur import (
    delete_struktur_for_guru,
    get_jabatan_choices,
    sync_struktur_sekolah,
)

from .models import (
    AnggotaTimRedaksi,
    FasilitasLab,
    FasilitasJurusan,
    FilePengumuman,
    FotoKegiatan,
    FotoTalent,
    GaleriFoto,
    IdentitasSekolah,
    Jurusan,
    KataAlumni,
    Kelas,
    Kompetensi,
    KontakSosial,
    Layanan,
    MataPelajaran,
    MitraIndustri,
    PeralatanLab,
    Pengumuman,
    ProspekKarir,
    RadjaChatLog,
    RadjaFaq,
    SchoolStatistics,
    Sertifikasi,
    StaffDanGuru,
    TestimoniAlumni,
    TimRedaksi,
    categoryPengumuman,
    ektra,
    ektraCategory,
    news,
    newsCategory,
    JadwalPelajaran,
)

admin.site.site_header = "Administrasi SMK Nurul Jadid"
admin.site.site_title = "Admin SMK Nurul Jadid"
admin.site.index_title = "Dashboard Administrasi"


class AdminImagePreviewWidget(AdminFileWidget):
    template_name = "admin/widgets/image_preview_input.html"

    class Media:
        js = ("js/admin-image-preview.js",)


def admin_image_thumbnail(url, alt, contain=False):
    if not url:
        return format_html(
            '<span class="admin-thumb admin-thumb--empty" aria-label="Belum ada gambar">-</span>'
        )
    image_class = "admin-thumb admin-thumb--contain" if contain else "admin-thumb"
    return format_html(
        '<a href="{url}" target="_blank" rel="noopener noreferrer" '
        'class="admin-thumb-link" title="Buka gambar">'
        '<img src="{url}" alt="{alt}" class="{image_class}" loading="lazy">'
        "</a>",
        url=url,
        alt=alt,
        image_class=image_class,
    )


class AdminImagePreviewMixin:
    formfield_overrides = {
        models.ImageField: {"widget": AdminImagePreviewWidget},
    }
    thumbnail_field = None
    thumbnail_contain = False

    @admin.display(description="Gambar")
    def thumbnail_preview(self, obj):
        field_file = (
            getattr(obj, self.thumbnail_field, None)
            if self.thumbnail_field
            else None
        )
        if not field_file:
            return admin_image_thumbnail("", "")
        return admin_image_thumbnail(
            field_file.url,
            str(obj),
            contain=self.thumbnail_contain,
        )


class KompetensiInline(admin.TabularInline):
    model = Kompetensi
    extra = 1


class MitraIndustriInline(AdminImagePreviewMixin, admin.TabularInline):
    model = MitraIndustri
    fields = ("nama", "website", "logo")
    extra = 1


class ProspekKarirInline(admin.TabularInline):
    model = ProspekKarir
    extra = 1


class FasilitasJurusanInline(admin.TabularInline):
    model = FasilitasJurusan
    extra = 1


class TestimoniAlumniInline(AdminImagePreviewMixin, admin.TabularInline):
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
            "Detail Jurusan: urutan 1 di section Profil Jurusan, urutan 2 di section Alumni Sukses."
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


class BaseGaleriFotoInline(AdminImagePreviewMixin, admin.TabularInline):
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


@admin.register(TimRedaksi)
class TimRedaksiAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    thumbnail_field = "logo"
    thumbnail_contain = True
    filter_horizontal = ("anggota",)
    list_display = ("nama", "thumbnail_preview", "created_at", "updated_at")
    search_fields = ("nama", "deskripsi")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("nama", "id")
    fieldsets = (
        ("Identitas", {"fields": ("nama", "logo", "deskripsi")}),
        (
            "Anggota",
            {
                "fields": ("anggota",),
                "description": (
                    "Pilih anggota yang sudah dibuat di menu Anggota Tim Redaksi."
                ),
            },
        ),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(AnggotaTimRedaksi)
class AnggotaTimRedaksiAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    thumbnail_field = "foto"
    list_display = ("nama", "thumbnail_preview", "job", "daftar_tim", "urutan", "aktif")
    list_filter = ("aktif",)
    search_fields = ("nama", "job", "tim_redaksi__nama")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("urutan", "id")
    fieldsets = (
        ("Anggota", {"fields": ("nama", "job", "foto", "deskripsi")}),
        ("Urutan & Status", {"fields": ("urutan", "aktif")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("tim_redaksi")

    @admin.display(description="Tim Redaksi")
    def daftar_tim(self, obj):
        names = [tim.nama for tim in obj.tim_redaksi.all()]
        return ", ".join(names) if names else "-"


class NewsAdminForm(forms.ModelForm):
    class Meta:
        model = news
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        tim = cleaned_data.get("tim_redaksi")
        anggota = cleaned_data.get("anggota_tim")
        if anggota:
            if not tim:
                self.add_error(
                    "anggota_tim",
                    "Pilih tim redaksi sebelum menambahkan anggota.",
                )
            elif any(
                not item.tim_redaksi.filter(pk=tim.pk).exists() for item in anggota
            ):
                self.add_error(
                    "anggota_tim",
                    "Anggota yang dipilih harus berasal dari tim redaksi yang sama.",
                )
        return cleaned_data


@admin.register(news)
class NewsAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    form = NewsAdminForm
    thumbnail_field = "image"
    list_display = (
        "title",
        "thumbnail_preview",
        "category",
        "tim_redaksi",
        "view_count",
        "created_at",
        "updated_at",
    )
    list_filter = ("category", "tim_redaksi", "created_at", "updated_at")
    search_fields = ("title", "content", "category__name", "tim_redaksi__nama")
    list_select_related = ("category", "tim_redaksi")
    readonly_fields = ("view_count", "created_at", "updated_at")
    autocomplete_fields = ("category", "tim_redaksi")
    filter_horizontal = ("anggota_tim",)
    ordering = ("-created_at",)
    fieldsets = (
        ("Konten", {"fields": ("title", "slug", "category", "content")}),
        ("Redaksi", {"fields": ("tim_redaksi", "anggota_tim")}),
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
class EktraAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    thumbnail_field = "image"
    list_display = (
        "title",
        "thumbnail_preview",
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
class MitraIndustriAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    thumbnail_field = "logo"
    thumbnail_contain = True
    list_display = ("nama", "thumbnail_preview", "jurusan", "website")
    list_filter = ("jurusan",)
    search_fields = ("nama", "website", "jurusan__nama")
    list_select_related = ("jurusan",)
    autocomplete_fields = ("jurusan",)
    ordering = ("nama",)


@admin.register(Jurusan)
class JurusanAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    thumbnail_field = "logo"
    thumbnail_contain = True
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
        "thumbnail_preview",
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


class BaseGaleriFotoAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    fixed_jenis = None
    thumbnail_field = "foto"
    fields = ("foto", "caption", "halaman", "section", "jurusan", "urutan", "created_at")
    list_display = (
        "caption",
        "thumbnail_preview",
        "halaman",
        "section",
        "jurusan",
        "urutan",
    )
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
    thumbnail_contain = True
    fields = ("foto", "caption", "halaman", "jurusan", "urutan", "created_at")
    list_display = ("caption", "thumbnail_preview", "halaman", "jurusan", "urutan")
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
class StaffDanGuruAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    form = StaffDanGuruAdminForm
    thumbnail_field = "image"
    list_display = (
        "nama",
        "thumbnail_preview",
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


class GuruByMapelSelect(forms.Select):
    def create_option(
        self, name, value, label, selected, index, subindex=None, attrs=None
    ):
        option = super().create_option(
            name, value, label, selected, index, subindex=subindex, attrs=attrs
        )
        instance = getattr(value, "instance", None)
        if instance is not None:
            mapel_ids = sorted(str(mapel.pk) for mapel in instance.mata_pelajaran.all())
            option["attrs"]["data-mapel-ids"] = " ".join(mapel_ids)
        return option


class JadwalPelajaranInline(admin.TabularInline):
    model = JadwalPelajaran
    extra = 0
    fields = ("hari", "jam_mulai", "jam_selesai", "mata_pelajaran", "guru")
    autocomplete_fields = ("mata_pelajaran",)
    ordering = ("hari", "jam_mulai")

    class Media:
        js = ("js/admin-jadwal-guru.js",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "guru":
            kwargs["queryset"] = StaffDanGuru.objects.prefetch_related(
                "mata_pelajaran"
            ).order_by("nama")
            kwargs["widget"] = GuruByMapelSelect()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Kelas)
class KelasAdmin(admin.ModelAdmin):
    list_display = ("nama", "tingkat", "jurusan", "aktif", "urutan")
    list_filter = ("tingkat", "jurusan", "aktif")
    list_editable = ("aktif", "urutan")
    search_fields = ("nama", "jurusan__nama")
    autocomplete_fields = ("jurusan",)
    inlines = [JadwalPelajaranInline]
    fields = ("nama", "tingkat", "jurusan", "aktif", "urutan")


@admin.register(FasilitasLab)
class FasilitasLabAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    thumbnail_field = "gambar"
    inlines = [PeralatanLabInline]
    list_display = (
        "nama_lab",
        "thumbnail_preview",
        "jurusan",
        "warna_tema",
        "created_at",
        "updated_at",
    )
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


@admin.register(RadjaFaq)
class RadjaFaqAdmin(admin.ModelAdmin):
    list_display = (
        "question",
        "ask_count",
        "hit_count",
        "is_cached",
        "is_active",
        "updated_at",
    )
    list_filter = ("is_cached", "is_active")
    list_editable = ("is_cached", "is_active")
    search_fields = ("question", "answer")
    readonly_fields = (
        "question",
        "question_key",
        "ask_count",
        "hit_count",
        "created_at",
        "updated_at",
    )
    ordering = ("-ask_count", "-updated_at", "id")
    fieldsets = (
        (
            "Pertanyaan",
            {
                "fields": (
                    "question",
                    "question_key",
                    "ask_count",
                    "hit_count",
                    "is_cached",
                    "is_active",
                )
            },
        ),
        ("Jawaban tersimpan", {"fields": ("answer",)}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(RadjaChatLog)
class RadjaChatLogAdmin(admin.ModelAdmin):
    list_display = ("question_preview", "created_at")
    list_filter = ("created_at",)
    search_fields = ("question", "answer")
    readonly_fields = ("question", "answer", "created_at")
    ordering = ("-created_at", "-id")
    dates = ("created_at",)

    @admin.display(description="Pertanyaan")
    def question_preview(self, obj):
        question = (obj.question or "").strip()
        if len(question) <= 80:
            return question
        return question[:79].rstrip() + "…"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return True


@admin.register(KataAlumni)
class KataAlumniAdmin(AdminImagePreviewMixin, admin.ModelAdmin):
    thumbnail_field = "foto"
    list_display = ("nama", "thumbnail_preview", "pekerjaan", "created_at")
    search_fields = ("nama", "pekerjaan", "pesan")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("id",)
    fieldsets = (
        ("Alumni", {"fields": ("nama", "pekerjaan", "pesan", "foto")}),
        ("Waktu", {"fields": ("created_at", "updated_at")}),
    )
