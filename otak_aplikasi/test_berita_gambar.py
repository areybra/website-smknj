import io
import re
import shutil
import tempfile

from PIL import Image
from django.contrib.staticfiles import finders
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

    def _foreground_tags(self, response, url):
        return [t for t in self._img_tags(response, url) if 'aria-hidden="true"' not in t]

    def _backdrop_tags(self, response, url):
        return [t for t in self._img_tags(response, url) if 'aria-hidden="true"' in t]

    def _assert_blur_fill_images(self, response, url):
        foreground = self._foreground_tags(response, url)
        backdrop = self._backdrop_tags(response, url)
        self.assertTrue(foreground, f"gambar {url} harus dirender")
        self.assertEqual(len(backdrop), len(foreground))
        for tag in foreground:
            self.assertIn("object-contain", tag)
            self.assertNotIn("object-cover", tag)
        for tag in backdrop:
            self.assertIn("object-cover", tag)
            self.assertIn("blur-lg", tag)
            self.assertIn('alt=""', tag)
        return foreground, backdrop

    def _assert_uniform_media_frames(self, response, expected_count):
        html = response.content.decode()
        frames = re.findall(r'<[a-z0-9]+\b[^>]*class="[^"]*\baspect-\[4/3\][^"]*"[^>]*>', html)
        self.assertEqual(len(frames), expected_count)
        for frame in frames:
            self.assertIn("overflow-hidden", frame)

    def test_berita_list_cards_use_uniform_blur_fill(self):
        items = [
            self._news("Potret", (450, 800)),
            self._news("Lanskap", (800, 600)),
            self._news("Persegi", (800, 800)),
        ]

        response = self.client.get("/berita/")

        self.assertEqual(response.status_code, 200)
        total_foreground = 0
        for item in items:
            foreground, _ = self._assert_blur_fill_images(response, item.image.url)
            total_foreground += len(foreground)
        self.assertEqual(total_foreground, 4)
        self._assert_uniform_media_frames(response, 4)
        html = response.content.decode()
        self.assertIn("items-stretch", html)
        self.assertEqual(len(re.findall(r'<article\b[^>]*class="[^"]*\bh-full\b', html)), 3)

    def test_detail_main_keeps_ratio_and_trending_uses_blur_fill(self):
        portrait = self._news("Potret Detail", (450, 800))
        other = self._news("Trending Lain", (800, 600))

        response = self.client.get(f"/berita/{portrait.slug}/")

        self.assertEqual(response.status_code, 200)
        main_tags = self._img_tags(response, portrait.image.url)
        self.assertEqual(len(main_tags), 1)
        self.assertIn("max-h-[70vh]", main_tags[0])
        self.assertIn("w-auto", main_tags[0])
        self.assertIn("h-auto", main_tags[0])
        self.assertNotIn("aspect-[4/3]", main_tags[0])
        self.assertNotIn("object-cover", main_tags[0])

        foreground, backdrop = self._assert_blur_fill_images(response, other.image.url)
        self.assertEqual(len(foreground), 1)
        self.assertEqual(len(backdrop), 1)
        self._assert_uniform_media_frames(response, 1)
        self.assertEqual(
            len(re.findall(r'<img\b[^>]*\bloading="lazy"[^>]*>', response.content.decode())),
            2,
        )

    def test_home_news_cards_use_uniform_blur_fill(self):
        items = [
            self._news("Beranda Potret", (450, 800)),
            self._news("Beranda Lanskap", (800, 600)),
            self._news("Beranda Persegi", (800, 800)),
        ]

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        total_foreground = 0
        for item in items:
            foreground, _ = self._assert_blur_fill_images(response, item.image.url)
            total_foreground += len(foreground)
        self.assertEqual(total_foreground, 3)
        self._assert_uniform_media_frames(response, 3)
        html = response.content.decode()
        self.assertIn("items-stretch", html)
        self.assertEqual(len(re.findall(r'<article\b[^>]*class="[^"]*\bh-full\b', html)), 3)

    def test_missing_image_uses_placeholder(self):
        item = news.objects.create(title="Tanpa Gambar", category=self.kategori)
        placeholder = "/static/images/placeholder/warm.svg"
        self.assertIsNotNone(finders.find("images/placeholder/warm.svg"))

        for url, expected_blocks in (("/berita/", 2), ("/", 1)):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            tags = self._img_tags(response, placeholder)
            self.assertEqual(len(tags), expected_blocks * 2)
            foreground = self._foreground_tags(response, placeholder)
            backdrop = self._backdrop_tags(response, placeholder)
            self.assertEqual(len(foreground), expected_blocks)
            self.assertEqual(len(backdrop), expected_blocks)
            for tag in foreground:
                self.assertIn("object-contain", tag)
                self.assertIn(item.title, tag)
            for tag in backdrop:
                self.assertIn("blur-lg", tag)
                self.assertIn('alt=""', tag)
            self._assert_uniform_media_frames(response, expected_blocks)

        response = self.client.get(f"/berita/{item.slug}/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            'class="block w-auto h-auto max-w-full max-h-[70vh] mx-auto"',
            response.content.decode(),
        )
