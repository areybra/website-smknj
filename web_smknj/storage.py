import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class CKEditor5Storage(FileSystemStorage):
    """Keep editor uploads in MEDIA_ROOT/uploads, the path CKEditor 4 used."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('location', os.path.join(settings.MEDIA_ROOT, 'uploads'))
        kwargs.setdefault('base_url', settings.MEDIA_URL.rstrip('/') + '/uploads/')
        super().__init__(*args, **kwargs)
