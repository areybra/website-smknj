from django.db import migrations

from otak_aplikasi.data_lab import LAB_PER_JURUSAN


def seed_labs(apps, schema_editor):
    Jurusan = apps.get_model('otak_aplikasi', 'Jurusan')
    FasilitasLab = apps.get_model('otak_aplikasi', 'FasilitasLab')
    PeralatanLab = apps.get_model('otak_aplikasi', 'PeralatanLab')

    for slug, data in LAB_PER_JURUSAN.items():
        jurusan = Jurusan.objects.filter(slug=slug).first()
        if jurusan is None:
            continue

        lab = FasilitasLab.objects.filter(jurusan=jurusan).order_by('id').first()
        if lab is None:
            lab = FasilitasLab.objects.create(
                jurusan=jurusan,
                nama_lab=data['nama_lab'],
                deskripsi=data['deskripsi'],
                gambar=None,
                icon=data['icon'],
                warna_tema=data['warna_tema'],
            )

        for kategori, nama in data['peralatan']:
            PeralatanLab.objects.get_or_create(
                fasilitas_lab=lab,
                nama_peralatan=nama,
                defaults={'kategori': kategori},
            )

        Jurusan.objects.filter(pk=jurusan.pk).update(lab_count=1)


class Migration(migrations.Migration):

    dependencies = [
        ('otak_aplikasi', '0017_restore_kontak_sosial'),
    ]

    operations = [
        migrations.RunPython(seed_labs, migrations.RunPython.noop),
    ]
