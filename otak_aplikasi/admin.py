from django.contrib import admin
from .models import (
    newsCategory, news, ektraCategory, ektra, Jurusan, Kompetensi,
    MitraIndustri, ProspekKarir, FasilitasJurusan, TestimoniAlumni,
    Sertifikasi, categoryPengumuman, Pengumuman, FilePengumuman,
    StaffDanGuru, MataPelajaran, FasilitasLab, PeralatanLab, SchoolStatistics,
    GaleriFoto, KontakSosial, StrukturSekolah, Layanan, IdentitasSekolah,
    VisiMisi, KataAlumni, Siswa
)

admin.site.register(newsCategory)
admin.site.register(news)
admin.site.register(ektraCategory)
admin.site.register(ektra)


class KompetensiInline(admin.TabularInline):
    model = Kompetensi
    extra = 1

class MitraIndustriInline(admin.TabularInline):
    model = MitraIndustri
    extra = 1


@admin.register(MitraIndustri)
class MitraIndustriAdmin(admin.ModelAdmin):
    list_display = ('nama', 'jurusan', 'logo')
    list_filter = ('jurusan',)
    search_fields = ('nama',)
    ordering = ('nama',)


class prospekKarirInline(admin.TabularInline):
    model = ProspekKarir
    extra = 1
class fasilitasJurusanInline(admin.TabularInline):
    model = FasilitasJurusan
    extra = 1        
class testimoniAlumniInline(admin.TabularInline):
    model = TestimoniAlumni
    extra = 1        
class sertifikasiInline(admin.TabularInline):
    model = Sertifikasi
    extra = 1               

class GaleriFotoInline(admin.TabularInline):
    model = GaleriFoto
    extra = 0
    fields = ('foto', 'jenis', 'halaman', 'section', 'caption', 'urutan')

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.filter(halaman=GaleriFoto.Halaman.JURUSAN)

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        base_fields = formset.form.base_fields
        base_fields['halaman'].initial = GaleriFoto.Halaman.JURUSAN
        base_fields['halaman'].choices = [(GaleriFoto.Halaman.JURUSAN, 'Detail Jurusan')]
        base_fields['section'].choices = [
            choice for choice in GaleriFoto.Section.choices
            if choice[0] in (GaleriFoto.Section.HERO, GaleriFoto.Section.GALERI)
        ]
        return formset

class jurusanAdmin(admin.ModelAdmin):
    inlines = [prospekKarirInline, fasilitasJurusanInline, testimoniAlumniInline, sertifikasiInline, KompetensiInline, MitraIndustriInline, GaleriFotoInline]     
admin.site.register(Jurusan, jurusanAdmin)

class GaleriFotoAdmin(admin.ModelAdmin):
    list_display = ('caption', 'jenis', 'halaman', 'section', 'jurusan', 'urutan')
    list_filter = ('jenis', 'halaman', 'section', 'jurusan')
    list_editable = ('urutan',)
    search_fields = ('caption',)

admin.site.register(GaleriFoto, GaleriFotoAdmin)

class KontakSosialAdmin(admin.ModelAdmin):
    list_display = ('nama', 'posisi', 'url', 'aktif')
    list_editable = ('posisi', 'aktif')
    list_filter = ('posisi', 'aktif')
    search_fields = ('nama', 'url')
    ordering = ('id',)

admin.site.register(KontakSosial, KontakSosialAdmin)

class FilePengumumanInline(admin.TabularInline):
    model = FilePengumuman
    extra = 1

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not request.user.is_superuser:
            queryset = queryset.filter(pengumuman__penting=True)
        return queryset

class pengumumanAdmin(admin.ModelAdmin):
    inlines = [FilePengumumanInline]    
    list_display = ('judul', 'category', 'penting', 'created_at', 'updated_at')
    list_filter = ('category', 'penting', 'created_at', 'updated_at')
    search_fields = ('judul', 'deskripsi')
    ordering = ('-created_at',)
    
    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not request.user.is_superuser:
            queryset = queryset.filter(penting=True)
        return queryset

admin.site.register(categoryPengumuman)
admin.site.register(Pengumuman, pengumumanAdmin)

class staffDanGuruAdmin(admin.ModelAdmin):
    list_display = ('nama', 'jabatan', 'pendidikan', 'is_produktif', 'created_at', 'updated_at')
    list_filter = ('pendidikan', 'jabatan', 'is_produktif', 'jurusan', 'created_at', 'updated_at')
    search_fields = ('nama', 'pendidikan')
    ordering = ('-created_at',)
    filter_horizontal = ('mata_pelajaran', 'jurusan')

admin.site.register(StaffDanGuru, staffDanGuruAdmin)


class StrukturSekolahAdmin(admin.ModelAdmin):
    list_display = ('nama', 'jabatan', 'guru', 'induk', 'urutan', 'aktif')
    list_editable = ('urutan', 'aktif')
    list_filter = ('aktif',)
    search_fields = ('nama', 'jabatan')
    autocomplete_fields = ('guru',)
    list_select_related = ('guru', 'induk')
    ordering = ('urutan', 'id')


admin.site.register(StrukturSekolah, StrukturSekolahAdmin)
admin.site.register(MataPelajaran)

class PeralatanLabInline(admin.TabularInline):
    model = PeralatanLab
    extra = 1

class FasilitasLabAdmin(admin.ModelAdmin):
    inlines = [PeralatanLabInline]
    list_display = ('nama_lab', 'jurusan', 'warna_tema', 'created_at', 'updated_at')
    list_filter = ('jurusan', 'warna_tema', 'created_at')
    search_fields = ('nama_lab', 'deskripsi', 'jurusan__nama')
    ordering = ('-created_at',)

admin.site.register(FasilitasLab, FasilitasLabAdmin)

class SchoolStatisticsAdmin(admin.ModelAdmin):
    list_display = ('total_siswa', 'total_instruktur', 'total_mitra', 'is_active', 'updated_at')
    list_filter = ('is_active', 'updated_at')
    readonly_fields = ('total_siswa', 'total_instruktur', 'total_mitra')
    fieldsets = (
        ('Data Siswa', {
            'fields': ('total_siswa', 'persentase_pertumbuhan_siswa', 'progress_siswa'),
            'description': 'Total siswa dihitung otomatis dari jumlah siswa di semua jurusan.'
        }),
        ('Data Instruktur', {
            'fields': ('total_instruktur', 'status_instruktur', 'progress_instruktur'),
            'description': 'Total instruktur dihitung otomatis dari guru unik yang terhubung ke jurusan.'
        }),
        ('Data Mitra Industri', {
            'fields': ('total_mitra', 'label_mitra'),
            'description': 'Jumlah mitra dihitung otomatis dari data Mitra Industri.'
        }),
        ('Status', {
            'fields': ('is_active', 'video_url')
        }),
    )

admin.site.register(SchoolStatistics, SchoolStatisticsAdmin)


class LayananAdmin(admin.ModelAdmin):
    list_display = ('nama', 'icon', 'urutan')
    list_editable = ('urutan',)
    search_fields = ('nama', 'deskripsi')
    ordering = ('urutan', 'id')

admin.site.register(Layanan, LayananAdmin)

admin.site.register(IdentitasSekolah)
admin.site.register(VisiMisi)


class KataAlumniAdmin(admin.ModelAdmin):
    list_display = ('nama', 'pekerjaan', 'created_at')
    search_fields = ('nama', 'pekerjaan', 'pesan')
    ordering = ('id',)

admin.site.register(KataAlumni, KataAlumniAdmin)


class SiswaAdmin(admin.ModelAdmin):
    list_display = ('nama', 'nisn', 'tanggal_lahir', 'status_kelulusan')
    search_fields = ('nama', 'nisn')
    list_filter = ('status_kelulusan', 'tanggal_lahir')
    ordering = ('nama', 'id')

admin.site.register(Siswa, SiswaAdmin)

