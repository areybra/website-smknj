import os
from django.utils.text import slugify
from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile

def compress_image(image, size=(800, 800), quality=85, keep_alpha=False, max_size=None):
    """
    Mengompres gambar sebelum disimpan ke database.

    max_size membatasi sisi terpanjang dalam piksel. Untuk gambar transparan
    (keep_alpha=True), batas bawaan 512 px.
    """
    if not image:
        return None

    img = Image.open(image)

    if keep_alpha:
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
        limit = max_size or 512
        img.thumbnail((limit, limit))
        output = BytesIO()
        img.save(output, format="WEBP", quality=quality, method=6)
        ext = ".webp"
    else:
        img = img.convert("RGB")
        if max_size:
            img.thumbnail((max_size, max_size))
        else:
            img.thumbnail(size)
        output = BytesIO()
        img.save(output, format="JPEG", quality=quality, optimize=True, progressive=True)
        ext = ".jpg"

    output.seek(0)
    name = os.path.splitext(image.name)[0] + ext
    return ContentFile(output.getvalue(), name=name)

def generate_unique_slug(model_class, text, slug_field='slug', exclude_pk=None):
    """
    Menghasilkan slug unik untuk model tertentu.
    """
    slug = slugify(text)
    unique_slug = slug
    counter = 1
    
    queryset = model_class.objects.filter(**{slug_field: unique_slug})
    if exclude_pk:
        queryset = queryset.exclude(pk=exclude_pk)
        
    while queryset.exists():
        unique_slug = f"{slug}-{counter}"
        queryset = model_class.objects.filter(**{slug_field: unique_slug})
        if exclude_pk:
            queryset = queryset.exclude(pk=exclude_pk)
        counter += 1
        
    return unique_slug
