from django.db import models
import os
import re
import uuid
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django_ckeditor_5.fields import CKEditor5Field
from django.contrib.auth.models import User
from django.utils import timezone
from .utils import compress_image, generate_unique_slug
from django.db.models import Sum


class ImageCompressedModel(models.Model):
    """Base model untuk auto-compress image saat save"""
    class Meta:
        abstract = True

    def preserve_alpha(self, field_name):
        return False

    def save(self, *args, **kwargs):
        # Cari semua ImageField di model
        for field in self._meta.fields:
            if isinstance(field, models.ImageField):
                image = getattr(self, field.name)
                if image:
                    keep_alpha = self.preserve_alpha(field.name)
                    try:
                        is_new = not self.pk or getattr(self.__class__.objects.get(pk=self.pk), field.name) != image
                        if is_new:
                            setattr(self, field.name, compress_image(image, keep_alpha=keep_alpha))
                    except self.__class__.DoesNotExist:
                        setattr(self, field.name, compress_image(image, keep_alpha=keep_alpha))
                    except Exception:
                        pass
        super().save(*args, **kwargs)


# Helper functions for upload paths
def news_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    name = slugify(str(instance))
    return f'news/images/{name}.{ext}'

def ektra_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    name = slugify(str(instance))
    return f'ektra/images/{name}.{ext}'

def testimoni_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    name = slugify(str(instance))
    return f'jurusan/testimoni/{name}.{ext}'

def staff_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    name = slugify(str(instance))
    return f'staff_dan_guru/{name}.{ext}'

def struktur_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    name = slugify(str(instance))
    return f'struktur/{name}.{ext}'

def lab_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    name = slugify(str(instance))
    return f'fasilitas_lab/images/{name}.{ext}'

class newsCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, blank=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(newsCategory, self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Kategori Berita"
        verbose_name_plural = "Kategori Berita"

class news(ImageCompressedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)

    content = CKEditor5Field(config_name='default', blank=True, null=True)
    image = models.ImageField(upload_to=news_upload_path, blank=True, null=True)
    video = models.URLField(blank=True, null=True)
    view_count = models.IntegerField(default=0)
    category = models.ForeignKey(newsCategory, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(news, self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Berita"
        verbose_name_plural = "Berita"

class ektraCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, blank=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(ektraCategory, self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Kategori Ekskul"
        verbose_name_plural = "Kategori Ekskul"

class ektra(ImageCompressedModel):
    jam = [
        ('07.00 - 09.00', '07.00 - 09.00'),
        ('09.00 - 11.00', '09.00 - 11.00'),
        ('11.00 - 13.00', '11.00 - 13.00'),
        ('13.00 - 15.00', '13.00 - 15.00'),
        ('15.00 - 17.00', '15.00 - 17.00'),
    ]
    hari = [
        ('Senin', 'Senin'),
        ('Selasa', 'Selasa'),
        ('Rabu', 'Rabu'),
        ('Kamis', 'Kamis'),
        ('Jumat', 'Jumat'),
        ('Sabtu', 'Sabtu'),
        ('Minggu', 'Minggu'),
    ]
    type_ektra_choices = [
        ('Wajib', 'Wajib'),
        ('Pilihan', 'Pilihan'),
    ]
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    pembina = models.CharField(max_length=200)
    lokasi = models.CharField(max_length=200)
    content = models.TextField(blank=True, null=True)
    jadwal = models.CharField(max_length=200, choices=jam)
    hari = models.CharField(max_length=200, choices=hari)
    type_ektra = models.CharField(max_length=200, choices=type_ektra_choices)
    siswa_aktif = models.IntegerField(default=0)
    prestasi = models.IntegerField(default=0)
    tahun = models.IntegerField()
    image = models.ImageField(upload_to=ektra_upload_path, blank=True, null=True)
    video = models.URLField(blank=True, null=True)
    view_count = models.IntegerField(default=0)
    category = models.ForeignKey(ektraCategory, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(ektra, self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Ekstrakurikuler"
        verbose_name_plural = "Ekstrakurikuler"

class Jurusan(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    kode_jurusan = models.CharField(max_length=50)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    deskripsi_singkat = models.TextField(blank=True, null=True)
    deskripsi_lengkap = CKEditor5Field(config_name='default', blank=True, null=True)
    tujuan = models.TextField(blank=True, null=True)
    gambar_utama = models.ImageField(upload_to='jurusan/images/', blank=True, null=True)
    kategori = models.CharField(max_length=100, default='Teknologi')
    durasi = models.CharField(max_length=50, default='3 Tahun')
    jumlah_siswa = models.PositiveIntegerField(default=0)
    guru_count = models.PositiveIntegerField(default=0)
    lab_count = models.PositiveIntegerField(default=0)
    serapan_kerja = models.CharField(max_length=10, default='95%')
    logo = models.ImageField(upload_to='jurusan/logos/', blank=True, null=True)
    kuota = models.PositiveIntegerField(default=40)
    
    # Kaprodi info
    kaprodi_nama = models.CharField(max_length=200, blank=True, null=True)
    kaprodi_email = models.EmailField(blank=True, null=True)
    kaprodi_foto = models.ImageField(upload_to='jurusan/kaprodi/', blank=True, null=True)
    
    kontak = models.CharField(max_length=100, blank=True, null=True)
    gedung = models.CharField(max_length=100, blank=True, null=True)
    view_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Jurusan, self.nama)
        super().save(*args, **kwargs)

    @property
    def kompetensi_hard(self):
        return self.kompetensi.filter(tipe='Hard')

    @property
    def kompetensi_soft(self):
        return self.kompetensi.filter(tipe='Soft')

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = "Jurusan"
        verbose_name_plural = "Jurusan"

class Kompetensi(models.Model):
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='kompetensi')
    TYPES = [('Hard', 'Hard Skill'), ('Soft', 'Soft Skill')]
    nama = models.CharField(max_length=200)
    deskripsi = models.TextField(blank=True, default='')
    tipe = models.CharField(max_length=10, choices=TYPES)

    def __str__(self):
        return f"{self.nama} ({self.jurusan.nama})"

class FasilitasJurusan(models.Model):
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='fasilitas')
    nama = models.CharField(max_length=200)
    deskripsi = models.TextField()
    icon = models.CharField(max_length=50, default='computer', help_text='Material Symbols name')

    def __str__(self):
        return f"{self.nama} ({self.jurusan.nama})"

class ProspekKarir(models.Model):
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='prospek_karir')
    posisi = models.CharField(max_length=200)
    deskripsi = models.TextField()
    rata_gaji = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.posisi} ({self.jurusan.nama})"

class Sertifikasi(models.Model):
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='sertifikasi')
    nama = models.CharField(max_length=200)
    penyelenggara = models.CharField(max_length=200)

    def __str__(self):
        return f"{self.nama} ({self.jurusan.nama})"

class MitraIndustri(models.Model):
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='mitra_industri')
    nama = models.CharField(max_length=200)
    logo = models.ImageField(upload_to='jurusan/mitra/', blank=True, null=True)

    def __str__(self):
        return f"{self.nama} ({self.jurusan.nama})"

class TestimoniAlumni(ImageCompressedModel):
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='testimoni_alumni')
    nama = models.CharField(max_length=200)
    jabatan = models.CharField(max_length=200)
    perusahaan = models.CharField(max_length=200)
    tahun_lulus = models.IntegerField()
    testimoni = models.TextField()
    image = models.ImageField(upload_to=testimoni_upload_path, blank=True, null=True)

    def __str__(self):
        return f"{self.nama} ({self.jurusan.nama})"

class GaleriFoto(ImageCompressedModel):
    class Halaman(models.TextChoices):
        BERANDA = 'beranda', 'Beranda'
        JURUSAN = 'jurusan', 'Detail Jurusan'

    class Section(models.TextChoices):
        HERO = 'hero', 'Hero'
        SAMBUTAN = 'sambutan', 'Sambutan'
        FILOSOFI = 'filosofi', 'Filosofi'
        GALERI = 'galeri', 'Galeri kegiatan'

    class Jenis(models.TextChoices):
        KEGIATAN = 'kegiatan', 'Foto kegiatan'
        CUTOUT = 'cutout', 'Cutout (latar dihapus)'

    foto = models.ImageField(upload_to='galeri/')
    jenis = models.CharField(max_length=10, choices=Jenis.choices, default=Jenis.KEGIATAN)
    caption = models.CharField(max_length=200, blank=True, help_text='Deskripsi kegiatan, bukan nama orang')
    halaman = models.CharField(max_length=20, choices=Halaman.choices, default=Halaman.BERANDA)
    section = models.CharField(max_length=20, choices=Section.choices, default=Section.HERO)
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, null=True, blank=True, related_name='galeri')
    urutan = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    SECTION_VALID = {
        Halaman.BERANDA: {Section.HERO, Section.SAMBUTAN, Section.FILOSOFI},
        Halaman.JURUSAN: {Section.HERO, Section.GALERI},
    }

    def preserve_alpha(self, field_name):
        return field_name == 'foto' and self.jenis == self.Jenis.CUTOUT

    def clean(self):
        if self.section not in self.SECTION_VALID.get(self.halaman, set()):
            raise ValidationError({'section': 'Section tidak tersedia untuk halaman ini.'})
        if self.halaman == self.Halaman.JURUSAN and not self.jurusan_id:
            raise ValidationError({'jurusan': 'Foto halaman jurusan wajib pilih jurusan.'})
        if self.jenis == self.Jenis.CUTOUT and self.foto and not self.foto.name.lower().endswith(('.png', '.webp')):
            raise ValidationError({'foto': 'Cutout harus PNG atau WebP transparan.'})

    def __str__(self):
        return self.caption or f'Foto {self.get_section_display()}'

    class Meta:
        ordering = ['halaman', 'section', 'urutan', 'id']
        verbose_name = 'Foto Galeri'
        verbose_name_plural = 'Foto Galeri'


class KontakSosial(models.Model):
    """Kanal kontak dan media sosial yang ditampilkan melingkar di beranda."""

    class Posisi(models.TextChoices):
        ATAS = 'atas', 'Atas'
        KANAN_ATAS = 'kanan_atas', 'Kanan atas'
        KANAN_BAWAH = 'kanan_bawah', 'Kanan bawah'
        BAWAH = 'bawah', 'Bawah'
        KIRI_BAWAH = 'kiri_bawah', 'Kiri bawah'
        KIRI_ATAS = 'kiri_atas', 'Kiri atas'

    POSISI_CLASS = {
        Posisi.ATAS: 'left-1/2 top-[6%]',
        Posisi.KANAN_ATAS: 'left-[88%] top-[28%]',
        Posisi.KANAN_BAWAH: 'left-[88%] top-[72%]',
        Posisi.BAWAH: 'left-1/2 top-[94%]',
        Posisi.KIRI_BAWAH: 'left-[12%] top-[72%]',
        Posisi.KIRI_ATAS: 'left-[12%] top-[28%]',
    }

    nama = models.CharField(max_length=50, help_text='Label yang tampil, contoh: WhatsApp')
    ikon = models.CharField(
        max_length=50,
        default='link',
        help_text='Nama ikon Material Symbols, contoh: chat, photo_camera, call, mail, location_on',
    )
    url = models.CharField(max_length=500, help_text='URL, mailto:, atau tel:')
    posisi = models.CharField(max_length=20, choices=Posisi.choices, default=Posisi.ATAS)
    aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Kontak & Media Sosial'
        verbose_name_plural = 'Kontak & Media Sosial'
        ordering = ['id']

    @property
    def posisi_class(self):
        return self.POSISI_CLASS.get(self.posisi, self.POSISI_CLASS[self.Posisi.ATAS])

    def __str__(self):
        return self.nama

class categoryPengumuman(models.Model):
    nama = models.CharField(max_length=200)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = "Kategori Pengumuman"
        verbose_name_plural = "Kategori Pengumuman"


def upload_pengumuman_file(instance, filename):
    nama_bersih = os.path.basename(filename)
    nama_bersih = re.sub(r'[^A-Za-z0-9._-]', '', nama_bersih)
    if not nama_bersih or nama_bersih in ('.', '..'):
        nama_bersih = 'file'
    return f'pengumuman/files/{nama_bersih}'

class Pengumuman(models.Model):
    judul = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    deskripsi = CKEditor5Field(config_name='default', blank=True, null=True)
    category = models.ForeignKey(categoryPengumuman, on_delete=models.CASCADE, related_name='pengumuman')
    penting = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    view_count = models.IntegerField(default=0)


    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Pengumuman, self.judul)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.judul

    class Meta:
        verbose_name = "Pengumuman"
        verbose_name_plural = "Pengumuman"

class FilePengumuman(models.Model):
    pengumuman = models.ForeignKey('Pengumuman', on_delete=models.CASCADE, related_name='files')
    file = models.FileField(upload_to=upload_pengumuman_file)
    # Public download identifier; hides sequential ids from enumeration.
    download_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    download_count = models.PositiveIntegerField(default=0)
    last_downloaded = models.DateTimeField(null=True, blank=True)
    last_downloaded_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='downloaded_pengumuman_files'
    )
    
    def file_name(self):
        return os.path.basename(self.file.name)

    def file_type(self):
        name, ext = os.path.splitext(self.file.name)
        return ext.lower().lstrip('.')

    def file_size(self):
        size = self.file.size
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        else:
            return f"{size / (1024 * 1024):.1f} MB"

    def __str__(self):
        return self.file_name()

    class Meta:
        verbose_name = "File Lampiran"
        verbose_name_plural = "File Lampiran"
class MataPelajaran(models.Model):
    nama = models.CharField(max_length=200)

    
    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = "Mata Pelajaran"
        verbose_name_plural = "Mata Pelajaran"

class StaffDanGuru(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    jabatan = models.CharField(max_length=200)
    masa_jabatan = models.CharField(max_length=100, blank=True, null=True)
    deskripsi = models.TextField()
    mata_pelajaran = models.ManyToManyField(MataPelajaran, related_name='guru_staff')
    jurusan = models.ManyToManyField(Jurusan, blank=True, related_name='guru')
    is_produktif = models.BooleanField(default=False, help_text='Guru mata pelajaran produktif kejuruan')
    pendidikan = models.CharField(max_length=200)
    image = models.ImageField(upload_to=staff_upload_path, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = "Guru & Staff"
        verbose_name_plural = "Guru & Staff"

class StrukturSekolah(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    jabatan = models.CharField(max_length=200)
    guru = models.ForeignKey(StaffDanGuru, on_delete=models.SET_NULL, blank=True, null=True,
                             related_name='struktur_jabatan')
    foto = models.ImageField(upload_to=struktur_upload_path, blank=True, null=True)
    induk = models.ForeignKey('self', on_delete=models.CASCADE, blank=True, null=True,
                              related_name='bawahan')
    urutan = models.PositiveSmallIntegerField(default=0)
    aktif = models.BooleanField(default=True)

    @property
    def foto_src(self):
        if self.foto:
            return self.foto.url
        if self.guru and self.guru.image:
            return self.guru.image.url
        return None

    def clean(self):
        if self.induk_id and self.induk_id == self.pk:
            raise ValidationError({'induk': 'Atasan tidak boleh dirinya sendiri.'})

    def __str__(self):
        return f"{self.jabatan} - {self.nama}"

    class Meta:
        verbose_name = "Struktur Sekolah"
        verbose_name_plural = "Struktur Sekolah"
        ordering = ['urutan', 'id']

class FasilitasLab(ImageCompressedModel):
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='laboratorium')
    nama_lab = models.CharField(max_length=200, help_text='Nama Laboratorium')
    deskripsi = models.TextField(help_text='Deskripsi singkat tentang laboratorium')
    gambar = models.ImageField(upload_to=lab_upload_path, blank=True, null=True)
    icon = models.CharField(max_length=50, default='terminal', help_text='Material Symbols icon name')
    warna_tema = models.CharField(max_length=50, default='blue', help_text='Warna tema untuk card (blue, purple, red, pink, green, dll)')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.nama_lab} - {self.jurusan.nama}"

    class Meta:
        verbose_name = "Laboratorium"
        verbose_name_plural = "Laboratorium"

class PeralatanLab(models.Model):
    KATEGORI_CHOICES = [
        ('Peralatan Utama', 'Peralatan Utama'),
        ('Fitur Tambahan', 'Fitur Tambahan'),
        ('Peralatan Produksi', 'Peralatan Produksi'),
        ('Workstation', 'Workstation'),
        ('Perangkat Lunak', 'Perangkat Lunak'),
        ('Robotika & IoT', 'Robotika & IoT'),
    ]
    
    fasilitas_lab = models.ForeignKey(FasilitasLab, on_delete=models.CASCADE, related_name='peralatan')
    nama_peralatan = models.CharField(max_length=200)
    kategori = models.CharField(max_length=50, choices=KATEGORI_CHOICES, default='Peralatan Utama')
    
    def __str__(self):
        return f"{self.nama_peralatan} - {self.fasilitas_lab.nama_lab}"

    class Meta:
        verbose_name = "Peralatan Lab"
        verbose_name_plural = "Peralatan Lab"

class SchoolStatistics(models.Model):
    """
    Model untuk menyimpan statistik sekolah yang ditampilkan di halaman beranda

    """
    video_url = models.URLField(
        max_length=500, 
        blank=True, 
        null=True, 
        help_text='Masukkan link YouTube (contoh: https://www.youtube.com/watch?v=...)',
        default='https://www.youtube.com/watch?v=NCMuVN4fFgo'
    )
    # Data Siswa
    @property
    def total_siswa(self):
        """Menghitung total siswa dari semua jurusan"""
        return Jurusan.objects.aggregate(total=Sum('jumlah_siswa'))['total'] or 0
    
    persentase_pertumbuhan_siswa = models.CharField(max_length=10, default='+0%', help_text='Contoh: +12%')
    progress_siswa = models.IntegerField(default=85, help_text='Progress bar (0-100)')
    
    # Data Instruktur/Guru
    @property
    def total_instruktur(self):
        """Menghitung total instruktur/guru dari semua jurusan"""
        return Jurusan.objects.aggregate(total=Sum('guru_count'))['total'] or 0
    
    status_instruktur = models.CharField(max_length=50, default='Sertifikasi', help_text='Status instruktur')
    progress_instruktur = models.IntegerField(default=95, help_text='Progress bar (0-100)')
    
    # Data Mitra Industri
    @property
    def total_mitra(self):
        return MitraIndustri.objects.count()
        
    label_mitra = models.CharField(max_length=50, default='Perusahaan', help_text='Label untuk mitra')
    
    # Metadata
    is_active = models.BooleanField(default=True, help_text='Aktifkan statistik ini')
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Statistik Sekolah'
        verbose_name_plural = 'Statistik Sekolah'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Statistik Sekolah - {self.updated_at.strftime('%d %B %Y')}"
    
    def save(self, *args, **kwargs):
        # Pastikan hanya ada satu statistik yang aktif
        if self.is_active:
            SchoolStatistics.objects.filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)


class Layanan(models.Model):
    icon = models.CharField(max_length=100, blank=True)
    nama = models.CharField(max_length=200)
    deskripsi = models.TextField(blank=True)
    urutan = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = 'Layanan'
        verbose_name_plural = 'Layanan'
        ordering = ['urutan', 'id']


class IdentitasSekolah(models.Model):
    nama = models.CharField(max_length=255, blank=True)
    tahun_berdiri = models.CharField(max_length=50, blank=True)
    tahun_beroperasi = models.CharField(max_length=50, blank=True)
    nsm = models.CharField(max_length=100, blank=True)
    npsn = models.CharField(max_length=100, blank=True)
    npwp = models.CharField(max_length=100, blank=True)
    status_akreditasi = models.CharField(max_length=100, blank=True)
    yayasan_penyelenggara = models.CharField(max_length=255, blank=True)
    nomer_telepon = models.CharField(max_length=100, blank=True)
    email = models.CharField(max_length=255, blank=True)
    website = models.CharField(max_length=255, blank=True)
    alamat = models.TextField(blank=True)
    desa = models.CharField(max_length=255, blank=True)
    kecamatan = models.CharField(max_length=255, blank=True)
    kota = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nama or 'Identitas Sekolah'

    class Meta:
        verbose_name = 'Identitas Sekolah'
        verbose_name_plural = 'Identitas Sekolah'


class ProfilSekolah(ImageCompressedModel):
    kalimat = models.TextField(blank=True)
    foto = models.ImageField(upload_to='profil_sekolah/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Profil Sekolah'

    class Meta:
        verbose_name = 'Profil Sekolah'
        verbose_name_plural = 'Profil Sekolah'


class VisiMisi(ImageCompressedModel):
    kalimat = models.TextField(blank=True)
    foto = models.ImageField(upload_to='visi_misi/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def _parse_kalimat(self):
        raw = self.kalimat or ''
        lines = [line.strip() for line in raw.replace('\r\n', '\n').replace('\r', '\n').split('\n')]
        lines = [line for line in lines if line]
        visi_index = next((i for i, line in enumerate(lines) if line.lower() == 'visi'), None)
        misi_index = next((i for i, line in enumerate(lines) if line.lower() == 'misi'), None)
        if visi_index is None or misi_index is None or visi_index >= misi_index:
            return None, None

        visi_lines = lines[visi_index + 1:misi_index]
        misi_lines = lines[misi_index + 1:]
        visi_text = ' '.join(visi_lines)
        misi_items = []
        for line in misi_lines:
            item = re.sub(r'^\s*\d+\s*[\.\)]\s*', '', line).strip()
            if item:
                misi_items.append(item)
        return visi_text, misi_items

    @property
    def visi_text(self):
        visi_text, misi_items = self._parse_kalimat()
        if visi_text is None:
            return (self.kalimat or '').strip()
        return visi_text

    @property
    def misi_items(self):
        visi_text, misi_items = self._parse_kalimat()
        if misi_items is None:
            return []
        return misi_items

    def __str__(self):
        return 'Visi & Misi'

    class Meta:
        verbose_name = 'Visi & Misi'
        verbose_name_plural = 'Visi & Misi'


class KataAlumni(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    pekerjaan = models.CharField(max_length=255, blank=True)
    pesan = models.TextField()
    foto = models.ImageField(upload_to='alumni/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = 'Kata Alumni'
        verbose_name_plural = 'Kata Alumni'
        ordering = ['id']


class Siswa(models.Model):
    class Status(models.TextChoices):
        LULUS = 'LULUS', 'Lulus'
        TIDAK_LULUS = 'TIDAK LULUS', 'Tidak Lulus'

    nama = models.CharField(max_length=200)
    nisn = models.CharField(max_length=40, db_index=True)
    tanggal_lahir = models.DateField()
    status_kelulusan = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.LULUS,
    )
    pdf_skl = models.FileField(upload_to='pdf_skl/', blank=True, null=True)
    keterangan = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.nama} ({self.nisn})'

    class Meta:
        verbose_name = 'Siswa'
        verbose_name_plural = 'Siswa'