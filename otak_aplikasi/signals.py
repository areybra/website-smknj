from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from .models import (
    news, newsCategory, Pengumuman, categoryPengumuman,
    Jurusan, Kelas, JadwalPelajaran, StaffDanGuru, ektra, ektraCategory, FasilitasLab,
    SchoolStatistics, MitraIndustri, FilePengumuman,
    MataPelajaran, TestimoniAlumni, Kompetensi, FasilitasJurusan,
    ProspekKarir, Sertifikasi, PeralatanLab, GaleriFoto, FotoKegiatan,
    FotoTalent, KontakSosial, Layanan, IdentitasSekolah, KataAlumni,
    StrukturSekolah,
)

def clear_all_cache():
    """Membersihkan seluruh cache aplikasi"""
    cache.clear()

@receiver([post_save, post_delete], sender=news)
@receiver([post_save, post_delete], sender=newsCategory)
@receiver([post_save, post_delete], sender=Pengumuman)
@receiver([post_save, post_delete], sender=categoryPengumuman)
@receiver([post_save, post_delete], sender=Jurusan)
@receiver([post_save, post_delete], sender=Kelas)
@receiver([post_save, post_delete], sender=JadwalPelajaran)
@receiver([post_save, post_delete], sender=StaffDanGuru)
@receiver([post_save, post_delete], sender=ektra)
@receiver([post_save, post_delete], sender=ektraCategory)
@receiver([post_save, post_delete], sender=FasilitasLab)
@receiver([post_save, post_delete], sender=SchoolStatistics)
@receiver([post_save, post_delete], sender=MitraIndustri)
@receiver([post_save, post_delete], sender=FilePengumuman)
@receiver([post_save, post_delete], sender=MataPelajaran)
@receiver([post_save, post_delete], sender=TestimoniAlumni)
@receiver([post_save, post_delete], sender=Kompetensi)
@receiver([post_save, post_delete], sender=FasilitasJurusan)
@receiver([post_save, post_delete], sender=ProspekKarir)
@receiver([post_save, post_delete], sender=Sertifikasi)
@receiver([post_save, post_delete], sender=PeralatanLab)
@receiver([post_save, post_delete], sender=GaleriFoto)
@receiver([post_save, post_delete], sender=FotoKegiatan)
@receiver([post_save, post_delete], sender=FotoTalent)
@receiver([post_save, post_delete], sender=KontakSosial)
@receiver([post_save, post_delete], sender=Layanan)
@receiver([post_save, post_delete], sender=IdentitasSekolah)
@receiver([post_save, post_delete], sender=KataAlumni)
@receiver([post_save, post_delete], sender=StrukturSekolah)
def invalidate_cache(sender, **kwargs):
    """Signal handler untuk menghapus cache saat data berubah"""
    clear_all_cache()
