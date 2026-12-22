import io
import re
import shutil
import tempfile

from PIL import Image
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from .models import news, newsCategory

TEMP_MEDIA = tempfile.mkdtemp(prefix="smknj_test_media_")


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class BeritaImageRatioTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")
        self.kategori = newsCategory.objects.create(name="Umum")

    def _news(self, title, size):
        buffer = io.BytesIO()
        Image.new("RGB", size, (20, 90, 160)).save(buffer, format="JPEG")
        filename = title.lower().replace(" ", "-") + ".jpg"
        return news.objects.create(
            title=title,
            category=self.kategori,
            image=SimpleUploadedFile(filename, buffer.getvalue(), content_type="image/jpeg"),
        )

    def _img_tags(self, response, url):
        html = response.content.decode()
        return re.findall(rf'<img[^>]*src="{re.escape(url)}"[^>]*>', html)

    def test_berita_list_images_follow_original_ratio(self):
        portrait = self._news("Potret", (450, 800))
        landscape = self._news("Lanskap", (800, 600))
        square = self._news("Persegi", (800, 800))

        response = self.client.get("/berita/")

        self.assertEqual(response.status_code, 200)
        for item in (portrait, landscape, square):
            tags = self._img_tags(response, item.image.url)
            self.assertTrue(tags, f"gambar {item.title} harus dirender sebagai <img>")
            for tag in tags:
                self.assertIn("h-auto", tag)
                self.assertNotIn("aspect-[4/3]", tag)
                self.assertNotIn("object-cover", tag)
        self.assertNotIn("bg-cover", response.content.decode())

    def test_detail_image_keeps_ratio_and_is_height_capped(self):
        portrait = self._news("Potret Detail", (450, 800))
        other = self._news("Trending Lain", (800, 600))

        response = self.client.get(f"/berita/{portrait.slug}/")

        self.assertEqual(response.status_code, 200)
        tags = self._img_tags(response, portrait.image.url)
        self.assertEqual(len(tags), 1)
        self.assertIn("max-h-[70vh]", tags[0])
        self.assertIn("w-auto", tags[0])
        self.assertIn("h-auto", tags[0])
        self.assertNotIn("aspect-[4/3]", tags[0])
        self.assertNotIn("object-cover", tags[0])

        trending_tags = self._img_tags(response, other.image.url)
        self.assertTrue(trending_tags)
        for tag in trending_tags:
            self.assertIn("h-auto", tag)
            self.assertNotIn("aspect-[4/3]", tag)
            self.assertNotIn("object-cover", tag)

    def test_home_news_images_follow_original_ratio(self):
        items = [
            self._news("Beranda Potret", (450, 800)),
            self._news("Beranda Lanskap", (800, 600)),
            self._news("Beranda Persegi", (800, 800)),
        ]

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        for item in items:
            tags = self._img_tags(response, item.image.url)
            self.assertTrue(tags, f"gambar {item.title} harus dirender sebagai <img>")
            for tag in tags:
                self.assertIn("h-auto", tag)
                self.assertNotIn("aspect-[16/10]", tag)
                self.assertNotIn("object-cover", tag)
