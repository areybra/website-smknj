from django.db import migrations


OLD = "Wakil Kepala Sekolah Bidang Humas"
NEW = "Wakil Kepala Sekolah Bidang HUBIN"


def rename_waka_humas(apps, schema_editor):
    StaffDanGuru = apps.get_model("otak_aplikasi", "StaffDanGuru")
    StrukturSekolah = apps.get_model("otak_aplikasi", "StrukturSekolah")
    StaffDanGuru.objects.filter(jabatan=OLD).update(jabatan=NEW)
    StrukturSekolah.objects.filter(jabatan=OLD).update(jabatan=NEW)


def restore_waka_humas(apps, schema_editor):
    StaffDanGuru = apps.get_model("otak_aplikasi", "StaffDanGuru")
    StrukturSekolah = apps.get_model("otak_aplikasi", "StrukturSekolah")
    StaffDanGuru.objects.filter(jabatan=NEW).update(jabatan=OLD)
    StrukturSekolah.objects.filter(jabatan=NEW).update(jabatan=OLD)


class Migration(migrations.Migration):

    dependencies = [
        ("otak_aplikasi", "0028_kelas_jadwalpelajaran"),
    ]

    operations = [
        migrations.RunPython(rename_waka_humas, restore_waka_humas),
    ]
