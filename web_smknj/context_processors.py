from otak_aplikasi.models import Jurusan, ektraCategory, newsCategory, IdentitasSekolah

def global_navbar_data(request):
    return {
        'nav_jurusan_list': Jurusan.objects.all(),
        'nav_news_categories': newsCategory.objects.all(),
        'identitas_sekolah': IdentitasSekolah.objects.first(),
    }
