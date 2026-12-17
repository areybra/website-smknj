from django.db import migrations


def clear_profil_sekolah(apps, schema_editor):
    ProfilSekolah = apps.get_model('otak_aplikasi', 'ProfilSekolah')
    ProfilSekolah.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('otak_aplikasi', '0018_lab_setiap_jurusan'),
    ]

    operations = [
        migrations.RunPython(clear_profil_sekolah, migrations.RunPython.noop),
    ]
