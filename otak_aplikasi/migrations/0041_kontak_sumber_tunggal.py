from collections import Counter

from django.db import migrations, models


POSISI_URUTAN = ['atas', 'kanan_atas', 'kanan_bawah', 'bawah']


def _urai_url(url):
    value = (url or '').strip()
    lower = value.lower()
    if lower.startswith('mailto:'):
        return 'mailto', value[len('mailto:'):].strip()
    if lower.startswith('tel:'):
        return 'tel', value[len('tel:'):].strip()
    return None, ''


def pindahkan_kontak_ke_identitas(apps, schema_editor):
    IdentitasSekolah = apps.get_model('otak_aplikasi', 'IdentitasSekolah')
    KontakSosial = apps.get_model('otak_aplikasi', 'KontakSosial')

    pindah = []
    for row in KontakSosial.objects.order_by('id'):
        jenis, nilai = _urai_url(row.url)
        if jenis:
            pindah.append((row, jenis, nilai))

    identitas = IdentitasSekolah.objects.order_by('id').first()
    if identitas is None and pindah:
        identitas = IdentitasSekolah.objects.create()

    if identitas is not None and pindah:
        berubah = False
        for row, jenis, nilai in pindah:
            if jenis == 'mailto' and not (identitas.email or '').strip():
                identitas.email = nilai
                berubah = True
            elif jenis == 'tel' and not (identitas.nomer_telepon or '').strip():
                identitas.nomer_telepon = nilai
                berubah = True
            row.delete()
        if berubah:
            identitas.save(update_fields=['email', 'nomer_telepon'])

    sisa = list(KontakSosial.objects.order_by('id'))
    jumlah = Counter(
        row.posisi for row in sisa if row.posisi in POSISI_URUTAN
    )
    for row in sisa:
        if row.posisi not in ('kiri_atas', 'kiri_bawah'):
            continue
        kosong = [posisi for posisi in POSISI_URUTAN if jumlah[posisi] == 0]
        if kosong:
            pilihan = kosong[0]
        else:
            pilihan = min(
                POSISI_URUTAN,
                key=lambda posisi: (jumlah[posisi], POSISI_URUTAN.index(posisi)),
            )
        row.posisi = pilihan
        row.save(update_fields=['posisi'])
        jumlah[pilihan] += 1


class Migration(migrations.Migration):

    dependencies = [
        ('otak_aplikasi', '0040_struktur_guru'),
    ]

    operations = [
        migrations.RunPython(
            pindahkan_kontak_ke_identitas,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name='kontaksosial',
            name='url',
            field=models.CharField(
                help_text='URL kanal (http/https). Kanal telepon dan email diatur di IdentitasSekolah.',
                max_length=500,
            ),
        ),
        migrations.AlterField(
            model_name='kontaksosial',
            name='posisi',
            field=models.CharField(
                choices=[
                    ('atas', 'Atas'),
                    ('kanan_atas', 'Kanan atas'),
                    ('kanan_bawah', 'Kanan bawah'),
                    ('bawah', 'Bawah'),
                ],
                default='atas',
                max_length=20,
            ),
        ),
    ]
