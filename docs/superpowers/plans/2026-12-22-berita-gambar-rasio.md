# Rasio Gambar Berita Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gambar berita ditampilkan utuh mengikuti rasio asli gambar di halaman berita, detail berita, dan beranda.

**Architecture:** Ganti background-image berasio tetap menjadi elemen `<img>` dengan `width:100%; height:auto`, sehingga tinggi frame mengikuti rasio intrinsik gambar tanpa crop. Detail page membatasi tinggi maksimal gambar dengan `max-h-[70vh]` dan lebar otomatis. Grid kartu memakai `items-start` agar kartu mengikuti tinggi gambarnya.

**Tech Stack:** Django templates, Tailwind CSS (CDN), Django TestCase, PIL.

**Spec:** `docs/superpowers/specs/2026-12-22-berita-gambar-rasio-design.md`

## Global Constraints
- Jangan commit `docs/superpowers/`, `deploy.env`, `web_smknj/local_settings.py`, `media/`, atau `*.sql`.
- Jangan ubah skema database atau proses kompresi gambar.
- Semua gambar berita tetap memakai badge kategori/overlay yang ada dan placeholder `images/placeholder/warm.svg` saat gambar kosong.

## Review Focus
- Gambar kosong tetap menampilkan placeholder tanpa error.
- Rasio 9:16, 4:3, dan 1:1 semuanya utuh tanpa crop dan tanpa overflow horizontal di mobile/desktop.
- Halaman detail tidak membuat gambar 9:16 terlalu tinggi (`max-h-[70vh]`).
- Kartu berita di grid tidak dipaksa sama tinggi sehingga tidak ada ruang kosong aneh di bawah gambar.
- `loading="lazy"` tidak dipasang pada gambar hero/utama yang terlihat langsung.

---

### Task 1: Halaman Berita dan Detail Berita

**Files:**
- Create: `otak_aplikasi/test_berita_gambar.py`
- Modify: `otak_aplikasi/templates/berita/berita.html`
- Modify: `otak_aplikasi/templates/berita/detail_berita.html`

**Interfaces:**
- Produces: `BeritaImageRatioTests` (helper `_news(title, size)` dan `_img_tags(response, url)`) yang dipakai lagi di Task 2.
- Produces: halaman `/berita/` dan `/berita/<slug>/` merender gambar berita sebagai `<img>` dengan kelas `w-full h-auto` (detail utama: `w-auto h-auto max-h-[70vh]`).

- [ ] **Step 1: Tulis test gagal**

Buat `otak_aplikasi/test_berita_gambar.py`:

```python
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
```

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar -v 2`
Expected: FAIL karena gambar masih dirender sebagai `<div>` background / masih memakai `aspect-[4/3]` dan `object-cover`.

- [ ] **Step 3: Ubah `berita.html` dan `detail_berita.html`**

Di `otak_aplikasi/templates/berita/berita.html`:
- Hero berita utama: hapus `aspect-[4/3]` dari wrapper; ganti `<div class="absolute inset-0 bg-cover bg-center image-zoom" role="img" ... style="background-image: ...">` menjadi
  `<img src="{% if berita_utama.image %}{{ berita_utama.image.url }}{% else %}{% static 'images/placeholder/warm.svg' %}{% endif %}" alt="Gambar Berita: {{ berita_utama.title }}" class="block w-full h-auto image-zoom">`. Overlay gradient tetap `absolute inset-0`.
- Berita utama di daftar: wrapper `<figure class="relative w-full overflow-hidden bg-sand self-start sm:self-center">` (hapus `aspect-[4/3] sm:aspect-auto sm:min-h-[220px] sm:self-stretch`); ganti div background menjadi `<img ... alt="Thumbnail: {{ berita_utama.title }}" class="block w-full h-auto image-zoom">`; ubah grid dalam kartu menjadi `class="grid sm:grid-cols-[minmax(180px,42%)_1fr] items-start"`.
- Grid daftar berita: ganti `items-stretch` menjadi `items-start`; hapus `h-full` dari `article` kartu berita lainnya.
- Kartu berita lainnya: wrapper `<figure class="relative w-full overflow-hidden bg-sand shrink-0">` (hapus `aspect-[4/3]`); ganti div background menjadi `<img ... alt="Thumbnail: {{ berita.title }}" class="block w-full h-auto image-zoom" loading="lazy">`.

Di `otak_aplikasi/templates/berita/detail_berita.html`:
- Figure gambar utama: `<figure class="relative rounded-3xl overflow-hidden mb-8 sm:mb-12 shadow-2xl w-fit max-w-full mx-auto bg-sand">`; `<img ... class="block w-auto h-auto max-w-full max-h-[70vh] mx-auto">`.
- Thumbnail Trending: `<div class="w-20 rounded-xl overflow-hidden shrink-0 border border-line shadow-sm bg-sand">` (hapus `aspect-[4/3]`); `<img ... class="block w-full h-auto group-hover:scale-110 transition-transform duration-500">` (hapus `h-full object-cover`).

- [ ] **Step 4: Jalankan test dan pastikan lulus**

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar -v 2`
Expected: PASS (2 test).

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/test_berita_gambar.py otak_aplikasi/templates/berita/berita.html otak_aplikasi/templates/berita/detail_berita.html
git commit -m "fix(berita): sesuaikan frame gambar dengan rasio asli"
```

---

### Task 2: Kartu Berita di Beranda

**Files:**
- Modify: `otak_aplikasi/test_berita_gambar.py`
- Modify: `otak_aplikasi/templates/index.html`

**Interfaces:**
- Consumes: `BeritaImageRatioTests._news` dan `_img_tags` dari Task 1.
- Produces: seksi Berita & Prestasi di `/` merender gambar berita sebagai `<img>` dengan `w-full h-auto`.

- [ ] **Step 1: Tambah test gagal**

Tambahkan method berikut ke `BeritaImageRatioTests`:

```python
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
```

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar.BeritaImageRatioTests.test_home_news_images_follow_original_ratio -v 2`
Expected: FAIL karena kartu berita beranda masih memakai `div` background dengan `aspect-[16/10]`/`bg-cover`.

- [ ] **Step 3: Ubah `index.html`**

Di seksi "Berita & Prestasi" `otak_aplikasi/templates/index.html`:
- Kartu berita pertama: ubah grid menjadi `class="grid md:grid-cols-[200px_1fr] items-start"`; wrapper gambar `<div class="relative w-full overflow-hidden bg-sand self-start md:self-center">` (hapus `aspect-[16/10] md:aspect-auto md:h-full md:min-h-[200px]`); ganti div background menjadi `<img src="{% if berita.image %}{{ berita.image.url }}{% else %}{% static 'images/placeholder/warm.svg' %}{% endif %}" alt="{{ berita.title }}" class="block w-full h-auto transition-transform duration-500 group-hover:scale-110">`; badge kategori tetap `absolute`.
- Grid kartu lainnya: tambahkan `items-start` pada grid di dalam pembungkus `col-span-2 md:col-span-3`; ubah wrapper gambar menjadi `<div class="relative w-full shrink-0 overflow-hidden bg-sand">` (hapus `aspect-[16/10] max-h-32 sm:max-h-72`); ganti div background menjadi `<img ... alt="{{ berita.title }}" class="block w-full h-auto transition-transform duration-500 group-hover:scale-110" loading="lazy">`; hapus `h-full` dari class `article` kartu berita lainnya.

- [ ] **Step 4: Jalankan seluruh test**

Run: `env/bin/python manage.py check && env/bin/python manage.py test otak_aplikasi --verbosity=0 --noinput`
Expected: PASS semua test.

- [ ] **Step 5: Verifikasi visual Playwright**

Buat sementara 3 berita dengan gambar 9:16, 4:3, dan 1:1 di database lokal, buka `/berita/`, `/berita/<slug>/`, dan `/` di viewport 1440×1000 dan 390×844. Pastikan lebar/tinggi gambar sesuai rasio, tidak ter-crop, dan `document.documentElement.scrollWidth <= clientWidth`. Hapus data gambar sementara setelah selesai.

- [ ] **Step 6: Commit**

```bash
git add otak_aplikasi/test_berita_gambar.py otak_aplikasi/templates/index.html
git commit -m "fix(beranda): gambar berita mengikuti rasio asli"
```
