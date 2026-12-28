from django.db import migrations, models
import django.db.models.deletion


def _normalize(value):
    return " ".join((value or "").split()).casefold()


def _find_staff_by_name(StaffDanGuru, nama):
    target = _normalize(nama)
    if not target:
        return None
    for staff in StaffDanGuru.objects.order_by("id"):
        if _normalize(staff.nama) == target:
            return staff
    return None


def backfill_pembina(apps, schema_editor):
    Ektra = apps.get_model("otak_aplikasi", "ektra")
    StaffDanGuru = apps.get_model("otak_aplikasi", "StaffDanGuru")

    for item in Ektra.objects.order_by("id"):
        nama = (item.pembina_lama or "").strip()
        if not nama:
            continue
        staff = _find_staff_by_name(StaffDanGuru, nama)
        if staff is None:
            staff = StaffDanGuru.objects.create(
                nama=nama,
                jabatan="Guru Mata Pelajaran",
                deskripsi="",
                pendidikan="",
            )
        item.pembina = staff
        item.save(update_fields=["pembina"])


class Migration(migrations.Migration):

    dependencies = [
        ("otak_aplikasi", "0038_jurusan_kaprodi"),
    ]

    operations = [
        migrations.RenameField(
            model_name="ektra",
            old_name="pembina",
            new_name="pembina_lama",
        ),
        migrations.AddField(
            model_name="ektra",
            name="pembina",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="ekstrakurikuler_dibina",
                to="otak_aplikasi.staffdanguru",
            ),
        ),
        migrations.RunPython(backfill_pembina, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="ektra",
            name="pembina_lama",
        ),
    ]
