from django.db import migrations


KONTAK_AWAL = [
    {
        'nama': 'WhatsApp',
        'ikon': 'chat',
        'url': 'https://wa.me/6281259075405',
        'posisi': 'atas',
    },
    {
        'nama': 'Instagram',
        'ikon': 'photo_camera',
        'url': 'https://www.instagram.com/smknuruljadid/',
        'posisi': 'kanan_atas',
    },
    {
        'nama': 'YouTube',
        'ikon': 'smart_display',
        'url': 'https://www.youtube.com/@smknuruljadid',
        'posisi': 'kanan_bawah',
    },
    {
        'nama': 'Lokasi',
        'ikon': 'location_on',
        'url': 'https://www.google.com/maps/search/?api=1&query=SMK+Nurul+Jadid+Paiton',
        'posisi': 'bawah',
    },
    {
        'nama': 'Email',
        'ikon': 'mail',
        'url': 'mailto:smknurja.paiton@gmail.com',
        'posisi': 'kiri_bawah',
    },
    {
        'nama': 'Telepon',
        'ikon': 'call',
        'url': 'tel:+6281259075405',
        'posisi': 'kiri_atas',
    },
]


def restore_kontak(apps, schema_editor):
    KontakSosial = apps.get_model('otak_aplikasi', 'KontakSosial')
    for item in KONTAK_AWAL:
        KontakSosial.objects.get_or_create(nama=item['nama'], defaults=item)


class Migration(migrations.Migration):

    dependencies = [
        ('otak_aplikasi', '0016_identitassekolah_kataalumni_layanan_profilsekolah_and_more'),
    ]

    operations = [
        migrations.RunPython(restore_kontak, migrations.RunPython.noop),
    ]
