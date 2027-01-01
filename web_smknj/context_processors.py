from django.core.cache import cache

from otak_aplikasi.models import KontakSosial, IdentitasSekolah

IDENTITAS_CACHE_KEY = 'global_identitas_sekolah'
KONTAK_CACHE_KEY = 'global_kontak_sosial_aktif'


def global_navbar_data(request):
    return {
        'identitas_sekolah': cache.get_or_set(
            IDENTITAS_CACHE_KEY,
            lambda: IdentitasSekolah.objects.first(),
            300,
        ),
        'kontak_sosial_aktif': cache.get_or_set(
            KONTAK_CACHE_KEY,
            lambda: list(KontakSosial.objects.filter(aktif=True).order_by('id')),
            300,
        ),
    }
