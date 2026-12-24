# Blur-Fill Gambar Berita Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Semua media berita memakai frame 4:3 seragam dengan gambar utama utuh (`object-contain`) dan latar blur dari gambar yang sama, sehingga kartu simetris tanpa crop.

**Architecture:** Satu partial template `berita/_news_media.html` merender dua lapisan gambar (backdrop blur `object-cover` + foreground `object-contain`) di dalam wrapper yang sudah `relative` dan `aspect-[4/3]`. Halaman `/berita/`, Beranda, dan thumbnail Trending memakai partial ini; grid kartu memakai `items-stretch` + `h-full` agar tinggi kartu seragam.

**Tech Stack:** Django templates, Tailwind CSS (CDN), Django TestCase, PIL.

**Spec:** `docs/superpowers/specs/2026-12-22-berita-gambar-blur-fill-design.md`

## Global Constraints
- Jangan commit `docs/superpowers/`, `deploy.env`, `web_smknj/local_settings.py`, `media/`, atau `*.sql`.
- Jangan ubah skema database, proses upload/kompresi, halaman hasil pencarian, atau gambar non-berita.
- Gambar utama halaman detail tetap memakai rasio asli dengan `max-h-[70vh]` tanpa perubahan markup.
- Placeholder `static/images/placeholder/warm.svg` dipakai kedua lapisan bila gambar kosong.
- Backdrop selalu `alt="" aria-hidden="true"`; hanya foreground yang punya `alt` semantik.

## Review Focus
- Semua kartu dalam satu baris grid memiliki tinggi/frame media sama untuk gambar 9:16, 4:3, dan 1:1.
- Foreground `object-contain` tidak pernah terpotong; backdrop blur menutup seluruh area frame tanpa tepi transparan.
- Placeholder tetap tampil di kedua lapisan dan tidak bocor ke `alt` ganda/aria.
- `loading="lazy"` hanya pada media kartu sekunder/trending, bukan hero/lead/detail utama.
- Badge, overlay gradient, caption, dan hover zoom tetap berada di atas gambar serta tidak terhalang lapisan foreground.

---

### Task 1: Partial Blur-Fill dan Halaman `/berita/`

**Files:**
- Create: `otak_aplikasi/templates/berita/_news_media.html`
- Modify: `otak_aplikasi/templates/berita/berita.html`
- Test: `otak_aplikasi/test_berita_gambar.py`

**Interfaces:**
- Produces: partial `berita/_news_media.html` dengan parameter `image`, `title`, `alt_prefix`, `zoom_class`, `lazy`. Partial merender `<div class="absolute inset-0 {{ zoom_class }}">` berisi backdrop blur `aria-hidden="true"` dan foreground `object-contain`; wrapper luar wajib `relative aspect-[4/3] overflow-hidden`.
- Produces: helper test `_foreground_tags(response, url)`, `_backdrop_tags(response, url)`, `_assert_blur_fill_images(response, url)`, `_assert_uniform_media_frames(response, expected_count)`.

- [ ] **Step 1: Tulis test gagal untuk `/berita/`**

Di `otak_aplikasi/test_berita_gambar.py` tambahkan helper:

```python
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
```

Ganti test daftar berita menjadi:

```python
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
```

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar.BeritaImageRatioTests.test_berita_list_cards_use_uniform_blur_fill -v 2`
Expected: FAIL karena belum ada dua lapisan/frame 4:3.

- [ ] **Step 3: Buat partial `_news_media.html` dan ubah `berita.html`**

Buat `otak_aplikasi/templates/berita/_news_media.html`:

```django
{% load static %}
<div class="absolute inset-0 {{ zoom_class }}">
    <img src="{% if image %}{{ image.url }}{% else %}{% static 'images/placeholder/warm.svg' %}{% endif %}"
        alt="" aria-hidden="true"
        class="absolute inset-0 block w-full h-full object-cover blur-lg scale-110 opacity-80 pointer-events-none"{% if lazy %} loading="lazy"{% endif %}>
    <img src="{% if image %}{{ image.url }}{% else %}{% static 'images/placeholder/warm.svg' %}{% endif %}"
        alt="{{ alt_prefix }}{{ title }}"
        class="relative block w-full h-full object-contain"{% if lazy %} loading="lazy"{% endif %}>
</div>
```

Di `otak_aplikasi/templates/berita/berita.html`:
- Hero: tambah `aspect-[4/3]` pada wrapper; ganti `<img>` menjadi `{% include "berita/_news_media.html" with image=berita_utama.image title=berita_utama.title alt_prefix="Gambar Berita: " %}`; biarkan overlay gradient setelahnya.
- Grid daftar: `items-start` -> `items-stretch`.
- Artikel lead: tambah `h-full flex flex-col`; grid dalam `items-start` -> `items-stretch flex-1`; figure `relative w-full overflow-hidden bg-sand self-start sm:self-center` -> `relative w-full aspect-[4/3] overflow-hidden bg-sand self-center`; ganti `<img>` dengan include `image=berita_utama.image title=berita_utama.title alt_prefix="Thumbnail: " zoom_class="image-zoom"`; badge tetap setelah include.
- Artikel kartu lain: tambah `h-full flex flex-col`; figure `relative w-full overflow-hidden bg-sand shrink-0` -> `relative w-full aspect-[4/3] overflow-hidden bg-sand shrink-0`; ganti `<img>` dengan include `image=berita.image title=berita.title alt_prefix="Thumbnail: " zoom_class="image-zoom" lazy=True`; badge tetap setelah include.

- [ ] **Step 4: Jalankan test daftar dan seluruh test**

Sesuaikan bagian `/berita/` pada `test_missing_image_uses_placeholder` agar mengharapkan dua lapisan (4 tag placeholder: 2 foreground + 2 backdrop) dan `_assert_uniform_media_frames(response, 2)`; bagian `/` dan detail tetap memakai ekspektasi lama sampai Task 2.

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar -v 2`
Expected: seluruh test file PASS.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/templates/berita/_news_media.html otak_aplikasi/templates/berita/berita.html otak_aplikasi/test_berita_gambar.py
git commit -m "feat(berita): terapkan blur-fill dan frame seragam di daftar berita"
```

---

### Task 2: Kartu Berita di Beranda

**Files:**
- Modify: `otak_aplikasi/templates/index.html`
- Test: `otak_aplikasi/test_berita_gambar.py`

**Interfaces:**
- Consumes: partial `berita/_news_media.html` dari Task 1 dan helper test `_assert_blur_fill_images`, `_assert_uniform_media_frames`.
- Produces: kartu Beranda memakai frame `aspect-[4/3]` + blur-fill, grid `items-stretch`, artikel `h-full`.

- [ ] **Step 1: Tulis test gagal Beranda**

Ganti `test_home_news_images_follow_original_ratio` menjadi:

```python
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
```

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar.BeritaImageRatioTests.test_home_news_cards_use_uniform_blur_fill -v 2`
Expected: FAIL karena Beranda masih memakai satu `<img>` tanpa frame seragam.

- [ ] **Step 3: Ubah `index.html`**

Di seksi "Berita & Prestasi" `otak_aplikasi/templates/index.html`:
- Kartu pertama: tambah `h-full` pada `<article>`; grid `md:grid-cols-[200px_1fr] items-start` -> `md:grid-cols-[200px_1fr] items-stretch flex-1`; wrapper media `relative w-full overflow-hidden bg-sand self-start md:self-center` -> `relative w-full aspect-[4/3] overflow-hidden bg-sand self-center`; ganti `<img>` dengan `{% include "berita/_news_media.html" with image=berita.image title=berita.title zoom_class="transition-transform duration-500 group-hover:scale-110" %}`; badge tetap setelah include.
- Grid kartu lainnya: `items-start` -> `items-stretch`; kartu `<article>` tambah `h-full`; wrapper media `relative w-full shrink-0 overflow-hidden bg-sand` -> `relative w-full aspect-[4/3] overflow-hidden bg-sand shrink-0`; ganti `<img>` dengan include yang sama ditambah `lazy=True`; badge tetap setelah include.

- [ ] **Step 4: Jalankan test Beranda dan seluruh file test**

Sesuaikan bagian `/` pada `test_missing_image_uses_placeholder` agar mengharapkan dua lapisan (2 tag placeholder: 1 foreground + 1 backdrop) dan `_assert_uniform_media_frames(response, 1)`.

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar -v 2`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add otak_aplikasi/templates/index.html otak_aplikasi/test_berita_gambar.py
git commit -m "feat(beranda): gunakan blur-fill dan frame seragam untuk kartu berita"
```

---

### Task 3: Thumbnail Trending Detail, Placeholder, dan Verifikasi Akhir

**Files:**
- Modify: `otak_aplikasi/templates/berita/detail_berita.html`
- Test: `otak_aplikasi/test_berita_gambar.py`

**Interfaces:**
- Consumes: partial `berita/_news_media.html` dan helper test Task 1.
- Produces: thumbnail Trending memakai frame `w-20 aspect-[4/3]` + blur-fill + `lazy=True`; gambar utama detail tidak berubah.

- [ ] **Step 1: Tulis/ubah test gagal detail dan placeholder**

Di `otak_aplikasi/test_berita_gambar.py` ganti test detail menjadi:

```python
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
        self.assertEqual(response.content.decode().count('loading="lazy"'), 2)
```

Perbarui `test_missing_image_uses_placeholder` agar menghitung dua lapisan:

```python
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
```

- [ ] **Step 2: Jalankan test untuk memastikan gagal**

Run: `env/bin/python manage.py test otak_aplikasi.test_berita_gambar -v 2`
Expected: FAIL pada test detail/placeholder karena Trending masih satu `<img>`.

- [ ] **Step 3: Ubah `detail_berita.html`**

Di blok Trending `otak_aplikasi/templates/berita/detail_berita.html`:
- Wrapper `<div class="w-20 rounded-xl overflow-hidden shrink-0 border border-line shadow-sm bg-sand">` -> `<div class="relative w-20 aspect-[4/3] rounded-xl overflow-hidden shrink-0 border border-line shadow-sm bg-sand">`.
- Ganti `<img>` di dalamnya dengan `{% include "berita/_news_media.html" with image=trending.image title=trending.title zoom_class="transition-transform duration-500 group-hover:scale-110" lazy=True %}`.
- Jangan ubah gambar utama detail (`w-fit max-w-full ... max-h-[70vh]`).

- [ ] **Step 4: Jalankan check dan seluruh test suite**

Run: `env/bin/python manage.py check && env/bin/python manage.py test otak_aplikasi --verbosity=0 --noinput`
Expected: `System check identified no issues`; `OK` semua test (99 test).

- [ ] **Step 5: Verifikasi visual Playwright**

Buat sementara 3 berita dengan gambar 9:16, 4:3, dan 1:1 (450×800, 800×600, 800×800) di database visual sementara; buka `/berita/`, `/berita/<slug>/`, dan `/` di viewport 1440×1000 dan 390×844. Pastikan:
- Semua frame media di grid berukuran sama (rasio 4:3).
- Foreground `object-contain` utuh; backdrop blur `object-cover` menutup sisi; tidak ada overflow horizontal.
- Kartu dalam grid memiliki tinggi sama; trend thumbnail seragam.
- Hapus data/media sementara setelah selesai.

- [ ] **Step 6: Commit**

```bash
git add otak_aplikasi/templates/berita/detail_berita.html otak_aplikasi/test_berita_gambar.py
git commit -m "feat(berita): seragamkan thumbnail trending dengan blur-fill"
```
