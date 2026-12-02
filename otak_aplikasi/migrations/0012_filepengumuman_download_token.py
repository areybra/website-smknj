import uuid

from django.db import migrations, models


def fill_download_tokens(apps, schema_editor):
    FilePengumuman = apps.get_model("otak_aplikasi", "FilePengumuman")
    for file_obj in FilePengumuman.objects.filter(download_token__isnull=True).iterator():
        file_obj.download_token = uuid.uuid4()
        file_obj.save(update_fields=["download_token"])


class Migration(migrations.Migration):

    dependencies = [
        ("otak_aplikasi", "0011_alter_jurusan_deskripsi_lengkap_alter_news_content_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="filepengumuman",
            name="download_token",
            field=models.UUIDField(null=True),
        ),
        migrations.RunPython(fill_download_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="filepengumuman",
            name="download_token",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
