from django.core.cache import cache
from django.test import Client, TestCase

from .models import Jurusan, news, newsCategory


class LegacyRedirectTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")
        self.kategori = newsCategory.objects.create(name="Kegiatan", slug="kegiatan")
        self.berita = news.objects.create(
            title="Berita Lama",
            content="Isi",
            category=self.kategori,
        )
        self.jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            slug="rpl",
        )

    def test_exact_legacy_routes_redirect_permanently(self):
        cases = {
            "/profil-smknj": "/profil-sekolah/",
            "/visi-misi-smknj": "/profil-sekolah/#visi-misi",
            "/identitas-smknj": "/profil-sekolah/",
            "/program-keahlian": "/program-studi/",
            "/galeri-foto": "/",
            "/galeri-video": "/#filosofi",
            "/daftar-berita": "/berita/",
            "/daftar-dokumen-smknj": "/pengumuman/",
            "/pengumuman-berbagai-informasi-smknj": "/pengumuman/",
            "/informasi-kelulusan": "/pengumuman/",
            "/cek-kelulusan": "/pengumuman/",
            "/spmb-smknj": "https://psb.nuruljadid.net/",
        }
        for old, new in cases.items():
            with self.subTest(old=old):
                response = self.client.get(old)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response["Location"], new)

    def test_mikrotik_academy_page_is_not_legacy_redirect(self):
        response = self.client.get("/mikrotik-academy/")
        self.assertEqual(response.status_code, 200)
        response = self.client.get("/mikrotik-academy")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/mikrotik-academy/")

    def test_kontak_old_route_redirects(self):
        response = self.client.get("/kontak")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/kontak/")

    def test_trailing_slash_variant_redirects(self):
        response = self.client.get("/profil-smknj/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/profil-sekolah/")

    def test_detail_berita_redirects_to_slug_and_keeps_query(self):
        response = self.client.get(
            f"/detail-berita/{self.berita.pk}",
            {"utm_source": "google"},
        )
        self.assertEqual(response.status_code, 301)
        self.assertEqual(
            response["Location"],
            f"/berita/{self.berita.slug}/?utm_source=google",
        )

    def test_detail_berita_missing_redirects_to_list(self):
        response = self.client.get("/detail-berita/999999")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/berita/")

    def test_program_keahlian_detail_redirects_to_slug(self):
        response = self.client.get(f"/program-keahlian/{self.jurusan.pk}")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/program-studi/rpl/")

    def test_program_keahlian_missing_redirects_to_list(self):
        response = self.client.get("/program-keahlian/999999")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/program-studi/")

    def test_download_skl_redirects_to_pengumuman(self):
        response = self.client.get("/download/skl/123")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/pengumuman/")

    def test_current_routes_are_not_redirected(self):
        response = self.client.get("/program-studi/rpl/")
        self.assertEqual(response.status_code, 200)
        response = self.client.get("/kontak/")
        self.assertEqual(response.status_code, 200)
