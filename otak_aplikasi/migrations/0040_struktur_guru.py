from django.db import migrations, models
import django.db.models.deletion


def _depth(node, by_id):
    depth = 0
    seen = {node.pk}
    parent_id = node.induk_id
    while parent_id and parent_id not in seen:
        parent = by_id.get(parent_id)
        if parent is None:
            break
        seen.add(parent.pk)
        depth += 1
        parent_id = parent.induk_id
    return depth


def backfill_struktur(apps, schema_editor):
    StrukturSekolah = apps.get_model("otak_aplikasi", "StrukturSekolah")
    StaffDanGuru = apps.get_model("otak_aplikasi", "StaffDanGuru")

    # 1. Salin referensi foto node ke guru bila foto guru masih kosong.
    for node in (
        StrukturSekolah.objects.exclude(guru_id__isnull=True)
        .exclude(foto="")
        .exclude(foto=None)
        .order_by("id")
    ):
        guru = StaffDanGuru.objects.filter(pk=node.guru_id).first()
        if guru is None or guru.image:
            continue
        foto_name = node.foto.name if node.foto else ""
        if foto_name:
            guru.image = foto_name
            guru.save(update_fields=["image"])

    # 2. Deduplikasi node untuk guru yang sama; simpan node id terkecil.
    kept_by_guru = {}
    for node in StrukturSekolah.objects.exclude(guru_id__isnull=True).order_by(
        "id"
    ):
        kept_id = kept_by_guru.get(node.guru_id)
        if kept_id is None:
            kept_by_guru[node.guru_id] = node.pk
            continue
        StrukturSekolah.objects.filter(induk_id=node.pk).update(induk_id=kept_id)
        node.delete()

    # 3. Hapus node tanpa guru dari yang terdalam ke yang paling atas.
    while True:
        orphans = list(StrukturSekolah.objects.filter(guru_id__isnull=True))
        if not orphans:
            break
        by_id = {node.pk: node for node in StrukturSekolah.objects.all()}
        orphan = max(orphans, key=lambda node: (_depth(node, by_id), node.pk))

        target_id = None
        seen = {orphan.pk}
        parent_id = orphan.induk_id
        while parent_id and parent_id not in seen:
            parent = by_id.get(parent_id)
            if parent is None:
                break
            seen.add(parent.pk)
            if parent.guru_id:
                target_id = parent.pk
                break
            parent_id = parent.induk_id

        StrukturSekolah.objects.filter(induk_id=orphan.pk).update(
            induk_id=target_id
        )
        orphan.delete()


class Migration(migrations.Migration):

    dependencies = [
        ("otak_aplikasi", "0039_ektra_pembina"),
    ]

    operations = [
        migrations.RunPython(backfill_struktur, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="struktursekolah",
            name="guru",
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="struktur_jabatan",
                to="otak_aplikasi.staffdanguru",
            ),
        ),
        migrations.RemoveField(
            model_name="struktursekolah",
            name="nama",
        ),
        migrations.RemoveField(
            model_name="struktursekolah",
            name="jabatan",
        ),
        migrations.RemoveField(
            model_name="struktursekolah",
            name="foto",
        ),
    ]
