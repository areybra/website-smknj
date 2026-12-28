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


def _find_staff_by_jabatan(StaffDanGuru, jurusan, kode_jurusan):
    target = _normalize(f"Ketua Program Keahlian {kode_jurusan or ''}")
    for staff in StaffDanGuru.objects.filter(jurusan=jurusan).order_by("id"):
        if _normalize(staff.jabatan) == target:
            return staff
    return None


def backfill_kaprodi(apps, schema_editor):
    StaffDanGuru = apps.get_model("otak_aplikasi", "StaffDanGuru")
    Jurusan = apps.get_model("otak_aplikasi", "Jurusan")

    for jurusan in Jurusan.objects.order_by("id"):
        nama = (jurusan.kaprodi_nama or "").strip()
        if nama:
            staff = _find_staff_by_name(StaffDanGuru, nama)
            if staff is None:
                staff = StaffDanGuru.objects.create(
                    nama=nama,
                    jabatan=f"Ketua Program Keahlian {jurusan.kode_jurusan or ''}".strip(),
                    deskripsi="",
                    pendidikan="",
                )
                staff.jurusan.add(jurusan)

            jurusan.kaprodi = staff
            jurusan.save(update_fields=["kaprodi"])

            changed = []
            email_lama = (jurusan.kaprodi_email or "").strip()
            if email_lama and not staff.email:
                staff.email = email_lama
                changed.append("email")
            foto_lama = jurusan.kaprodi_foto.name if jurusan.kaprodi_foto else ""
            if foto_lama and not staff.image:
                staff.image = foto_lama
                changed.append("image")
            if changed:
                staff.save(update_fields=changed)
        else:
            staff = _find_staff_by_jabatan(
                StaffDanGuru, jurusan, jurusan.kode_jurusan
            )
            if staff is not None:
                jurusan.kaprodi = staff
                jurusan.save(update_fields=["kaprodi"])


class Migration(migrations.Migration):

    dependencies = [
        ("otak_aplikasi", "0037_remove_urutan_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="staffdanguru",
            name="email",
            field=models.EmailField(blank=True, default="", max_length=254),
        ),
        migrations.AddField(
            model_name="jurusan",
            name="kaprodi",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="jurusan_dipimpin",
                to="otak_aplikasi.staffdanguru",
            ),
        ),
        migrations.RunPython(backfill_kaprodi, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="jurusan",
            name="kaprodi_nama",
        ),
        migrations.RemoveField(
            model_name="jurusan",
            name="kaprodi_email",
        ),
        migrations.RemoveField(
            model_name="jurusan",
            name="kaprodi_foto",
        ),
    ]
