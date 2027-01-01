import os

from django.apps import apps
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import models as django_models

from otak_aplikasi.models import ImageCompressedModel
from otak_aplikasi.utils import compress_image


class Command(BaseCommand):
    help = (
        'Proses ulang gambar lama agar memakai kompresi '
        'dan batas ukuran terbaru.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Hitung perubahan tanpa menyimpan file atau database.',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Simpan hasil walau file baru tidak lebih kecil.',
        )
        parser.add_argument(
            '--model',
            help='Batasi ke satu label model, contoh otak_aplikasi.MitraIndustri.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        force = options['force']
        target = (options.get('model') or '').lower()
        total = changed = skipped = failed = 0
        saved_bytes = 0

        for model in apps.get_models():
            if model._meta.abstract or not issubclass(model, ImageCompressedModel):
                continue
            if model is ImageCompressedModel:
                continue
            label = model._meta.label.lower()
            if target and label != target:
                continue
            image_fields = [
                field
                for field in model._meta.fields
                if isinstance(field, django_models.ImageField)
            ]
            if not image_fields:
                continue

            for obj in model.objects.all().iterator():
                for field in image_fields:
                    total += 1
                    status, old_size, new_size = self._process(
                        obj, field, dry_run=dry_run, force=force
                    )
                    if status == 'changed':
                        changed += 1
                        saved_bytes += max(0, old_size - new_size)
                        self.stdout.write(
                            f'{label}.{obj.pk}.{field.name}: '
                            f'{old_size} -> {new_size} byte'
                        )
                    elif status == 'skipped':
                        skipped += 1
                    else:
                        failed += 1
                        self.stderr.write(
                            f'Gagal memproses {label}.{obj.pk}.{field.name}'
                        )

        prefix = 'DRY RUN: ' if dry_run else ''
        self.stdout.write(
            f'{prefix}gambar={total} berubah={changed} '
            f'dilewati={skipped} gagal={failed} '
            f'hemat={saved_bytes} byte'
        )

    def _process(self, obj, field, dry_run=False, force=False):
        field_file = getattr(obj, field.name)
        if not field_file or not field_file.name:
            return 'skipped', 0, 0

        storage = field.storage
        old_name = field_file.name
        try:
            with storage.open(old_name, 'rb') as handle:
                raw = handle.read()
            old_size = len(raw)
            keep_alpha = obj.preserve_alpha(field.name)
            max_size = obj.image_max_size(field.name)
            compressed = compress_image(
                ContentFile(raw, name=old_name),
                keep_alpha=keep_alpha,
                max_size=max_size,
            )
            new_bytes = compressed.read()
        except Exception:
            return 'failed', 0, 0

        new_size = len(new_bytes)
        if new_size >= old_size and not force:
            return 'skipped', old_size, new_size

        new_name = os.path.splitext(old_name)[0] + os.path.splitext(compressed.name)[1]
        if dry_run:
            return 'changed', old_size, new_size

        try:
            if new_name == old_name:
                storage.delete(old_name)
            elif storage.exists(new_name):
                storage.delete(new_name)
            saved_name = storage.save(new_name, ContentFile(new_bytes))
            if new_name != old_name:
                storage.delete(old_name)
            type(obj).objects.filter(pk=obj.pk).update(**{field.name: saved_name})
        except Exception:
            return 'failed', old_size, new_size
        return 'changed', old_size, new_size
