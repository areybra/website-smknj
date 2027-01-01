from django.db import models
import os
import re
import uuid
from django.core.cache import cache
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

    # Batas sisi gambar (px) per field. Field lain memakai batas bawaan compress_image.
    image_max_sizes = {}

    def preserve_alpha(self, field_name):
        return False

    def image_max_size(self, field_name):
        return self.image_max_sizes.get(field_name)

    def save(self, *args, **kwargs):
        # Cari semua ImageField di model
        for field in self._meta.fields:
            if isinstance(field, models.ImageField):
                image = getattr(self, field.name)
                if image:
                    keep_alpha = self.preserve_alpha(field.name)
                    max_size = self.image_max_size(field.name)
                    try:
                        is_new = not self.pk or getattr(self.__class__.objects.get(pk=self.pk), field.name) != image
                        if is_new:
                            setattr(self, field.name, compress_image(image, keep_alpha=keep_alpha, max_size=max_size))
                    except self.__class__.DoesNotExist:
                        setattr(self, field.name, compress_image(image, keep_alpha=keep_alpha, max_size=max_size))
                    except Exception:
                        pass
        super().save(*args, **kwargs)


# Helper functions for upload paths
def _random_upload_name(folder, filename):
    """Buat nama file acak agar nama asli dari perangkat tidak terbawa."""
    _, ext = os.path.splitext(filename)
    ext = re.sub(r'[^a-z0-9.]', '', ext.lower())
    return f'{folder}{uuid.uuid4().hex}{ext}'

def news_upload_path(instance, filename):
    return _random_upload_name('news/images/', filename)

def ektra_upload_path(instance, filename):
    return _random_upload_name('ektra/images/', filename)

def testimoni_upload_path(instance, filename):
    return _random_upload_name('jurusan/testimoni/', filename)

def staff_upload_path(instance, filename):
    return _random_upload_name('staff_dan_guru/', filename)

def struktur_upload_path(instance, filename):
    return _random_upload_name('struktur/', filename)

def lab_upload_path(instance, filename):
    return _random_upload_name('fasilitas_lab/images/', filename)

def trainer_upload_path(instance, filename):
    return _random_upload_name('trainer_mikrotik/', filename)

def jurusan_images_upload_path(instance, filename):
    return _random_upload_name('jurusan/images/', filename)

def jurusan_logos_upload_path(instance, filename):
    return _random_upload_name('jurusan/logos/', filename)

def jurusan_kaprodi_upload_path(instance, filename):
    return _random_upload_name('jurusan/kaprodi/', filename)

def jurusan_mitra_upload_path(instance, filename):
    return _random_upload_name('jurusan/mitra/', filename)

def galeri_upload_path(instance, filename):
    return _random_upload_name('galeri/', filename)

def alumni_upload_path(instance, filename):
    return _random_upload_name('alumni/', filename)

def tim_redaksi_logo_upload_path(instance, filename):
    return _random_upload_name('tim_redaksi/logos/', filename)

def anggota_tim_redaksi_upload_path(instance, filename):
    return _random_upload_name('tim_redaksi/anggota/', filename)

class newsCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, blank=True)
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

class TimRedaksi(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    logo = models.ImageField(upload_to=tim_redaksi_logo_upload_path, blank=True, null=True)
    deskripsi = models.TextField(blank=True)
    anggota = models.ManyToManyField(
        'AnggotaTimRedaksi',
        blank=True,
        related_name='tim_redaksi',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def preserve_alpha(self, field_name):
        return field_name == 'logo'

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = "Tim Redaksi"
        verbose_name_plural = "Tim Redaksi"
        ordering = ['nama', 'id']
        db_table = 'otak_aplikasi_tim_redaksi'

class AnggotaTimRedaksi(ImageCompressedModel):
    image_max_sizes = {'foto': 256}

    nama = models.CharField(max_length=200)
    job = models.CharField(max_length=150, verbose_name="Job / Peran")
    foto = models.ImageField(upload_to=anggota_tim_redaksi_upload_path, blank=True, null=True)
    deskripsi = models.TextField(blank=True)
    kontak = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Kontak",
        help_text=(
            "Kontak yang dapat dihubungi, misalnya WhatsApp, Instagram, "
            "GitHub, atau lainnya."
        ),
    )
    urutan = models.PositiveSmallIntegerField(
        default=0,
        help_text=(
            "Semakin kecil angkanya, semakin awal tampil. "
            "Contoh: 1 tampil sebelum 2; 0 tampil paling awal."
        ),
    )
    aktif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.nama} - {self.job}"

    class Meta:
        verbose_name = "Anggota Tim Redaksi"
        verbose_name_plural = "Anggota Tim Redaksi"
        ordering = ['urutan', 'id']

class news(ImageCompressedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)

    content = CKEditor5Field(config_name='default', blank=True, null=True)
    image = models.ImageField(upload_to=news_upload_path, blank=True, null=True)
    view_count = models.IntegerField(default=0)
    category = models.ForeignKey(newsCategory, on_delete=models.CASCADE)
    tim_redaksi = models.ForeignKey(
        TimRedaksi,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='berita',
    )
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
    pembina = models.CharField(max_length=200, blank=True, null=True)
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

    @property
    def pembina_nama(self):
        return self.pembina or "Belum ditentukan"

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Ekstrakurikuler"
        verbose_name_plural = "Ekstrakurikuler"

class Jurusan(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    kode_jurusan = models.CharField(max_length=50)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    deskripsi_lengkap = CKEditor5Field(config_name='default', blank=True, null=True)
    gambar_utama = models.ImageField(upload_to=jurusan_images_upload_path, blank=True, null=True)
    kategori = models.CharField(max_length=100, default='Teknologi')
    durasi = models.CharField(max_length=50, default='3 Tahun')
    jumlah_siswa = models.PositiveIntegerField(default=0)
    serapan_kerja = models.CharField(max_length=10, default='95%')
    logo = models.ImageField(upload_to=jurusan_logos_upload_path, blank=True, null=True)
    kuota = models.PositiveIntegerField(default=40)
    
    kaprodi = models.ForeignKey(
        'StaffDanGuru',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='jurusan_dipimpin',
    )
    
    kontak = models.CharField(max_length=100, blank=True, null=True)
    gedung = models.CharField(max_length=100, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Jurusan, self.nama)
        super().save(*args, **kwargs)

    def preserve_alpha(self, field_name):
        return field_name == 'logo'

    @property
    def guru_count(self):
        annotated = getattr(self, 'guru_total', None)
        return annotated if annotated is not None else self.guru.count()

    @property
    def lab_count(self):
        annotated = getattr(self, 'lab_total', None)
        return annotated if annotated is not None else self.laboratorium.count()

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

class MitraIndustri(ImageCompressedModel):
    image_max_sizes = {'logo': 256}

    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='mitra_industri')
    nama = models.CharField(max_length=200)
    website = models.URLField(
        max_length=500,
        blank=True,
        default='',
        verbose_name='Link Website / Kontak',
        help_text='Contoh: https://perusahaan.co.id atau https://wa.me/6281234567890',
    )
    logo = models.ImageField(upload_to=jurusan_mitra_upload_path, blank=True, null=True)

    def preserve_alpha(self, field_name):
        return field_name == 'logo'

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
    image_max_sizes = {'foto': 900}

    class Halaman(models.TextChoices):
        BERANDA = 'beranda', 'Beranda'
        JURUSAN = 'jurusan', 'Detail Jurusan'

    class Section(models.TextChoices):
        HERO = 'hero', 'Hero'
        SAMBUTAN = 'sambutan', 'Sambutan'
        FILOSOFI = 'filosofi', 'Filosofi'
        GALERI = 'galeri', 'Galeri kegiatan'
        CTA = 'cta', 'CTA Mulai Langkahmu'

    class Jenis(models.TextChoices):
        KEGIATAN = 'kegiatan', 'Foto kegiatan'
        CUTOUT = 'cutout', 'Cutout (latar dihapus)'

    foto = models.ImageField(upload_to=galeri_upload_path)
    jenis = models.CharField(max_length=10, choices=Jenis.choices, default=Jenis.KEGIATAN)
    caption = models.CharField(max_length=200, blank=True, help_text='Deskripsi kegiatan, bukan nama orang')
    halaman = models.CharField(max_length=20, choices=Halaman.choices, default=Halaman.BERANDA)
    section = models.CharField(max_length=20, choices=Section.choices, default=Section.HERO)
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, null=True, blank=True, related_name='galeri')
    created_at = models.DateTimeField(auto_now_add=True)

    SECTION_VALID = {
        Halaman.BERANDA: {Section.HERO, Section.SAMBUTAN, Section.FILOSOFI, Section.CTA},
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
        ordering = ['halaman', 'section', 'id']
        verbose_name = 'Foto Galeri'
        verbose_name_plural = 'Foto Galeri'


class _GaleriFotoJenisManager(models.Manager):
    jenis = None

    def get_queryset(self):
        return super().get_queryset().filter(jenis=self.jenis)

    def create(self, **kwargs):
        kwargs.setdefault('jenis', self.jenis)
        return super().create(**kwargs)


class FotoKegiatanManager(_GaleriFotoJenisManager):
    jenis = GaleriFoto.Jenis.KEGIATAN


class FotoTalentManager(_GaleriFotoJenisManager):
    jenis = GaleriFoto.Jenis.CUTOUT


class FotoKegiatan(GaleriFoto):
    objects = FotoKegiatanManager()

    class Meta:
        proxy = True
        verbose_name = 'Foto Kegiatan'
        verbose_name_plural = 'Foto Kegiatan'

    def save(self, *args, **kwargs):
        self.jenis = self.Jenis.KEGIATAN
        super().save(*args, **kwargs)


class FotoTalent(GaleriFoto):
    objects = FotoTalentManager()

    class Meta:
        proxy = True
        verbose_name = 'Foto Talent'
        verbose_name_plural = 'Foto Talent'


class KontakSosial(models.Model):
    """Kanal kontak dan media sosial yang ditampilkan melingkar di beranda."""

    class Posisi(models.TextChoices):
        ATAS = 'atas', 'Atas'
        KANAN_ATAS = 'kanan_atas', 'Kanan atas'
        KANAN_BAWAH = 'kanan_bawah', 'Kanan bawah'
        BAWAH = 'bawah', 'Bawah'

    POSISI_CLASS = {
        'atas': 'left-1/2 top-[6%]',
        'kanan_atas': 'left-[88%] top-[28%]',
        'kanan_bawah': 'left-[88%] top-[72%]',
        'bawah': 'left-1/2 top-[94%]',
        'kiri_bawah': 'left-[12%] top-[72%]',
        'kiri_atas': 'left-[12%] top-[28%]',
    }

    nama = models.CharField(max_length=50, help_text='Label yang tampil, contoh: WhatsApp')
    ikon = models.CharField(
        max_length=50,
        default='link',
        help_text='Nama ikon Material Symbols, contoh: chat, photo_camera, call, mail, location_on',
    )
    url = models.CharField(
        max_length=500,
        help_text='URL kanal (http/https). Kanal telepon dan email diatur di IdentitasSekolah.',
    )
    posisi = models.CharField(max_length=20, choices=Posisi.choices, default=Posisi.ATAS)
    aktif = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Kontak & Media Sosial'
        verbose_name_plural = 'Kontak & Media Sosial'
        ordering = ['id']

    def clean(self):
        super().clean()
        url = (self.url or '').strip().lower()
        if url.startswith(('mailto:', 'tel:')):
            raise ValidationError({
                'url': (
                    'Kanal telepon dan email diatur di IdentitasSekolah, '
                    'bukan di Kontak & Media Sosial.'
                )
            })

    @property
    def posisi_class(self):
        return self.POSISI_CLASS.get(self.posisi, self.POSISI_CLASS['atas'])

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
    return _random_upload_name('pengumuman/files/', filename)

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

class Kelas(models.Model):
    TINGKAT_CHOICES = [
        ('X', 'X'),
        ('XI', 'XI'),
        ('XII', 'XII'),
    ]

    nama = models.CharField(max_length=100, unique=True)
    tingkat = models.CharField(max_length=3, choices=TINGKAT_CHOICES)
    jurusan = models.ForeignKey(Jurusan, on_delete=models.CASCADE, related_name='kelas')
    aktif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = 'Kelas'
        verbose_name_plural = 'Kelas'
        ordering = ('tingkat', 'nama', 'id')


class StaffDanGuru(ImageCompressedModel):
    image_max_sizes = {'image': 640}

    nama = models.CharField(max_length=200)
    jabatan = models.CharField(max_length=200)
    email = models.EmailField(blank=True, default='')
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

class JadwalPelajaran(models.Model):
    HARI_CHOICES = [
        ('Senin', 'Senin'),
        ('Selasa', 'Selasa'),
        ('Rabu', 'Rabu'),
        ('Kamis', 'Kamis'),
        ('Sabtu', 'Sabtu'),
        ('Ahad', 'Ahad'),
    ]

    kelas = models.ForeignKey(Kelas, on_delete=models.CASCADE, related_name='jadwal')
    hari = models.CharField(max_length=10, choices=HARI_CHOICES)
    jam_mulai = models.TimeField()
    jam_selesai = models.TimeField()
    mata_pelajaran = models.ForeignKey(
        MataPelajaran,
        on_delete=models.PROTECT,
        related_name='jadwal_pelajaran',
    )
    guru = models.ForeignKey(
        StaffDanGuru,
        on_delete=models.PROTECT,
        related_name='jadwal_pelajaran',
    )

    def clean(self):
        errors = {}
        if self.jam_mulai and self.jam_selesai and self.jam_selesai <= self.jam_mulai:
            errors['jam_selesai'] = 'Jam selesai harus lebih besar dari jam mulai.'

        if self.guru_id and self.mata_pelajaran_id:
            guru_terpaut = StaffDanGuru.objects.filter(
                pk=self.guru_id,
                mata_pelajaran=self.mata_pelajaran_id,
            ).exists()
            if not guru_terpaut:
                errors['guru'] = ['Guru yang dipilih tidak mengajar mata pelajaran ini.']

        if self.kelas_id and self.hari and self.jam_mulai and self.jam_selesai:
            bentrok = JadwalPelajaran.objects.filter(
                kelas_id=self.kelas_id,
                hari=self.hari,
                jam_mulai__lt=self.jam_selesai,
                jam_selesai__gt=self.jam_mulai,
            )
            if self.pk:
                bentrok = bentrok.exclude(pk=self.pk)
            if bentrok.exists():
                errors['jam_mulai'] = 'Jadwal bentrok dengan jadwal lain di kelas ini.'

        if self.guru_id and self.hari and self.jam_mulai and self.jam_selesai:
            bentrok_guru = JadwalPelajaran.objects.filter(
                guru_id=self.guru_id,
                hari=self.hari,
                jam_mulai__lt=self.jam_selesai,
                jam_selesai__gt=self.jam_mulai,
            )
            if self.pk:
                bentrok_guru = bentrok_guru.exclude(pk=self.pk)
            if bentrok_guru.exists():
                errors.setdefault('guru', []).append(
                    'Guru sudah memiliki jadwal di kelas lain pada jam tersebut.'
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.kelas.nama} - {self.hari} {self.jam_mulai:%H:%M}-{self.jam_selesai:%H:%M}"

    class Meta:
        verbose_name = 'Jadwal Pelajaran'
        verbose_name_plural = 'Jadwal Pelajaran'
        ordering = ('hari', 'jam_mulai', 'id')


class StrukturSekolah(ImageCompressedModel):
    guru = models.OneToOneField(StaffDanGuru, on_delete=models.PROTECT,
                                related_name='struktur_jabatan')
    induk = models.ForeignKey('self', on_delete=models.CASCADE, blank=True, null=True,
                              related_name='bawahan')
    aktif = models.BooleanField(default=True)

    @property
    def foto_src(self):
        if self.guru and self.guru.image:
            return self.guru.image.url
        return None

    @property
    def nama_tampil(self):
        return self.guru.nama

    @property
    def jabatan_tampil(self):
        from .struktur import canonical_jabatan
        return canonical_jabatan(self.guru.jabatan)

    def clean(self):
        if self.induk_id and self.induk_id == self.pk:
            raise ValidationError({'induk': 'Atasan tidak boleh dirinya sendiri.'})

    def __str__(self):
        return f"{self.jabatan_tampil} - {self.nama_tampil}"

    class Meta:
        verbose_name = "Struktur Sekolah"
        verbose_name_plural = "Struktur Sekolah"
        ordering = ['id']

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
        return cache.get_or_set(
            f'school_stats_{self.pk}_total_siswa',
            lambda: Jurusan.objects.aggregate(total=Sum('jumlah_siswa'))['total'] or 0,
            300,
        )
    
    persentase_pertumbuhan_siswa = models.CharField(max_length=10, default='+0%', help_text='Contoh: +12%')
    progress_siswa = models.IntegerField(default=85, help_text='Progress bar (0-100)')
    
    # Data Instruktur/Guru
    @property
    def total_instruktur(self):
        """Menghitung guru unik yang terhubung ke minimal satu jurusan"""
        return cache.get_or_set(
            f'school_stats_{self.pk}_total_instruktur',
            lambda: StaffDanGuru.objects.filter(jurusan__isnull=False).distinct().count(),
            300,
        )
    
    status_instruktur = models.CharField(max_length=50, default='Sertifikasi', help_text='Status instruktur')
    progress_instruktur = models.IntegerField(default=95, help_text='Progress bar (0-100)')
    
    # Data Mitra Industri
    @property
    def total_mitra(self):
        return cache.get_or_set(
            f'school_stats_{self.pk}_total_mitra',
            lambda: MitraIndustri.objects.count(),
            300,
        )
        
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

    @property
    def alamat_lengkap(self):
        parts = []
        for value in (self.alamat, self.desa, self.kecamatan, self.kota):
            cleaned = ' '.join((value or '').split())
            if cleaned:
                parts.append(cleaned)
        return ', '.join(parts)

    @property
    def telepon_href(self):
        value = (self.nomer_telepon or '').strip()
        return f'tel:{value}' if value else ''

    @property
    def email_href(self):
        value = (self.email or '').strip()
        return f'mailto:{value}' if value else ''

    def __str__(self):
        return self.nama or 'Identitas Sekolah'

    class Meta:
        verbose_name = 'Identitas Sekolah'
        verbose_name_plural = 'Identitas Sekolah'


class KataAlumni(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    pekerjaan = models.CharField(max_length=255, blank=True)
    pesan = models.TextField()
    foto = models.ImageField(upload_to=alumni_upload_path, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nama

    class Meta:
        verbose_name = 'Kata Alumni'
        verbose_name_plural = 'Kata Alumni'
        ordering = ['id']


class RadjaFaq(models.Model):
    question = models.CharField(max_length=500)
    question_key = models.CharField(max_length=64, unique=True)
    answer = models.TextField(blank=True)
    ask_count = models.PositiveIntegerField(default=0)
    hit_count = models.PositiveIntegerField(default=0)
    is_cached = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.question

    class Meta:
        verbose_name = 'FAQ Radja'
        verbose_name_plural = 'FAQ Radja'
        ordering = ['-ask_count', '-updated_at', 'id']


class RadjaChatLog(models.Model):
    question = models.CharField(max_length=500)
    answer = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.question[:80]

    class Meta:
        verbose_name = 'Log Riset Radja'
        verbose_name_plural = 'Log Riset Radja'
        ordering = ['-created_at', '-id']


class TrainerMikroTik(ImageCompressedModel):
    nama = models.CharField(max_length=200)
    sertifikasi = models.CharField(max_length=200)
    deskripsi = models.TextField(blank=True, default='')
    image = models.ImageField(upload_to=trainer_upload_path, blank=True, null=True)
    urutan = models.PositiveIntegerField(default=0)
    aktif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def preserve_alpha(self, field_name):
        return field_name == 'image'

    def __str__(self):
        return self.nama

    class Meta:
        ordering = ('urutan', 'id')
        verbose_name = 'Trainer MikroTik'
