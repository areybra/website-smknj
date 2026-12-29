from otak_aplikasi.models import (
    Jurusan,
    KontakSosial,
    ektraCategory,
    newsCategory,
    IdentitasSekolah,
)

def global_navbar_data(request):
    return {
        'nav_jurusan_list': Jurusan.objects.all(),
        'nav_news_categories': newsCategory.objects.all(),
        'identitas_sekolah': IdentitasSekolah.objects.first(),
        'kontak_sosial_aktif': KontakSosial.objects.filter(aktif=True).order_by('id'),
    }
