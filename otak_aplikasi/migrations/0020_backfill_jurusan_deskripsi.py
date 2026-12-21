from django.db import migrations
from django.utils.html import escape


def backfill_deskripsi_lengkap(apps, schema_editor):
    Jurusan = apps.get_model('otak_aplikasi', 'Jurusan')
    queryset = Jurusan.objects.all().only(
        'id', 'deskripsi_singkat', 'deskripsi_lengkap'
    )
    for jurusan in queryset.iterator():
        if (jurusan.deskripsi_lengkap or '').strip():
            continue
        singkat = (jurusan.deskripsi_singkat or '').strip()
        if not singkat:
            continue
        Jurusan.objects.filter(pk=jurusan.pk).update(
            deskripsi_lengkap=f'<p>{escape(singkat)}</p>'
        )


class Migration(migrations.Migration):

    dependencies = [
        ('otak_aplikasi', '0019_clear_profil_sekolah'),
    ]

    operations = [
        migrations.RunPython(backfill_deskripsi_lengkap, migrations.RunPython.noop),
    ]
