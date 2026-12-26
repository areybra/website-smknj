import io
import json
import urllib.error
from datetime import time
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from . import radja
from .models import (
    IdentitasSekolah,
    JadwalPelajaran,
    Jurusan,
    Kelas,
    Kompetensi,
    Layanan,
    MataPelajaran,
    Pengumuman,
    StaffDanGuru,
    categoryPengumuman,
    ektra,
    ektraCategory,
    news,
    newsCategory,
)


class FakeGeminiResponse:
    def __init__(self, payload=None, raw=None):
        self.raw = raw if raw is not None else json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self.raw


class RadjaContextTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_context_uses_school_data_and_strips_html(self):
        IdentitasSekolah.objects.create(
            nama="SMK Nurul Jadid",
            alamat="Jl. KH. Zaini Mun'im",
            nomer_telepon="+62 812-0000",
            email="info@example.sch.id",
        )
        jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            deskripsi_lengkap="<p>Belajar <strong>pemrograman</strong> aplikasi.</p>",
            kaprodi_nama="Bu Kaprodi",
        )
        Kompetensi.objects.create(
            jurusan=jurusan,
            nama="Pemrograman Web",
            deskripsi="<p>Membuat <em>website</em>.</p>",
            tipe="Hard",
        )
        kategori_ekskul = ektraCategory.objects.create(name="Olahraga")
        ektra.objects.create(
            title="Futsal",
            pembina="Pak Pembina",
            lokasi="Lapangan",
            content="<p>Latihan rutin futsal.</p>",
            jadwal="15.00 - 17.00",
            hari="Jumat",
            type_ektra="Pilihan",
            tahun=2026,
            category=kategori_ekskul,
        )
        kategori_berita = newsCategory.objects.create(name="Prestasi")
        news.objects.create(
            title="Juara LKS",
            slug="juara-lks",
            content="<p>Siswa meraih <strong>juara</strong>.</p>",
            category=kategori_berita,
        )
        kategori_pengumuman = categoryPengumuman.objects.create(nama="Akademik")
        Pengumuman.objects.create(
            judul="Jadwal Asesmen",
            deskripsi="<p>Asesmen dimulai <strong>Senin</strong>.</p>",
            category=kategori_pengumuman,
        )
        guru = StaffDanGuru.objects.create(
            nama="Pak Guru",
            jabatan="Guru Produktif",
            deskripsi="Mengajar pemrograman.",
            pendidikan="S1 Informatika",
        )
        mapel = MataPelajaran.objects.create(nama="Pemrograman Dasar")
        kelas = Kelas.objects.create(
            nama="X RPL 1", tingkat="X", jurusan=jurusan
        )
        JadwalPelajaran.objects.create(
            kelas=kelas,
            hari="Senin",
            jam_mulai=time(7, 0),
            jam_selesai=time(8, 30),
            mata_pelajaran=mapel,
            guru=guru,
        )
        Layanan.objects.create(nama="Bimbingan Karir", deskripsi="Layanan konseling kerja.")

        context = radja.build_school_context()

        self.assertIn("SMK Nurul Jadid", context)
        self.assertIn("Rekayasa Perangkat Lunak", context)
        self.assertIn("Belajar pemrograman aplikasi.", context)
        self.assertIn("Pemrograman Web", context)
        self.assertIn("Membuat website.", context)
        self.assertIn("Futsal", context)
        self.assertIn("Latihan rutin futsal.", context)
        self.assertIn("Jadwal Asesmen", context)
        self.assertIn("Asesmen dimulai Senin.", context)
        self.assertIn("Pak Guru", context)
        self.assertIn("X RPL 1", context)
        self.assertIn("Pemrograman Dasar", context)
        self.assertIn("Bimbingan Karir", context)
        self.assertIn("/program-studi/rekayasa-perangkat-lunak/", context)
        self.assertIn("/ektrakurikuler/futsal/", context)
        self.assertIn("/pengumuman/jadwal-asesmen/", context)
        self.assertIn("/berita/juara-lks/", context)
        self.assertIn("Juara LKS", context)
        self.assertIn("/kontak/", context)
        self.assertNotIn("<p>", context)
        self.assertNotIn("<strong>", context)
        self.assertNotIn("<em>", context)

    def test_context_includes_static_profile_and_links(self):
        context = radja.build_school_context()

        self.assertIn("SMK Pusat Keunggulan", context)
        self.assertIn("https://psb.nuruljadid.net/", context)
        self.assertIn("/jadwal-kelas/", context)
        self.assertIn("/program-studi/", context)


class RadjaHistoryTests(TestCase):
    def test_history_drops_invalid_roles_and_unanswered_turns(self):
        history = [
            {"role": "model", "text": "Tanpa sapaan pengguna"},
            {"role": "user", "text": "Halo"},
            {"role": "assistant", "text": "Peran tidak dikenal"},
            {"role": "model", "text": "Hai"},
            {"role": "user", "text": "Belum dijawab"},
            "bukan dict",
            {"role": "model", "text": ""},
        ]

        self.assertEqual(
            radja.normalize_history(history),
            [
                {"role": "user", "text": "Halo"},
                {"role": "model", "text": "Hai"},
            ],
        )

    def test_history_is_limited_to_twelve_messages(self):
        history = []
        for index in range(10):
            history.append({"role": "user", "text": f"Pertanyaan {index}"})
            history.append({"role": "model", "text": f"Jawaban {index}"})

        result = radja.normalize_history(history)

        self.assertEqual(len(result), 12)
        self.assertEqual(result[0]["role"], "user")
        self.assertEqual(result[-1]["role"], "model")
        self.assertEqual(result[-2]["text"], "Pertanyaan 9")


@override_settings(
    GEMINI_API_KEY="test-api-key",
    GEMINI_MODEL="gemini-2.5-flash",
    GEMINI_REQUEST_TIMEOUT=12,
    GEMINI_MAX_OUTPUT_TOKENS=256,
    GEMINI_API_BASE="https://generativelanguage.googleapis.com/v1beta",
)
class RadjaGeminiClientTests(TestCase):
    def test_generate_content_payload_and_parsing(self):
        payload = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "Halo, "},
                            {"text": "saya Radja."},
                        ]
                    }
                }
            ]
        }
        with patch(
            "otak_aplikasi.radja.urllib.request.urlopen",
            return_value=FakeGeminiResponse(payload=payload),
        ) as mock_urlopen:
            reply = radja.generate_radja_reply(
                "Apa kabar?",
                [
                    {"role": "user", "text": "Halo"},
                    {"role": "model", "text": "Hai"},
                ],
            )

        self.assertEqual(reply, "Halo, saya Radja.")
        mock_urlopen.assert_called_once()

        request = mock_urlopen.call_args.args[0]
        self.assertIn(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.5-flash:generateContent",
            request.full_url,
        )
        headers = {key.lower(): value for key, value in request.header_items()}
        self.assertEqual(headers["x-goog-api-key"], "test-api-key")
        self.assertEqual(headers["content-type"], "application/json")

        body = json.loads(request.data.decode("utf-8"))
        prompt = body["systemInstruction"]["parts"][0]["text"]
        self.assertIn("KONTEKS DATA SEKOLAH", prompt)
        self.assertIn("**teks tebal**", prompt)
        self.assertIn("*teks miring*", prompt)
        self.assertIn("[label](URL)", prompt)
        self.assertIn("/program-studi/<slug>/", prompt)
        self.assertIn("/berita/<slug>/", prompt)
        self.assertIn("/pengumuman/<slug>/", prompt)
        self.assertEqual(
            body["contents"],
            [
                {"role": "user", "parts": [{"text": "Halo"}]},
                {"role": "model", "parts": [{"text": "Hai"}]},
                {"role": "user", "parts": [{"text": "Apa kabar?"}]},
            ],
        )
        self.assertEqual(body["generationConfig"]["maxOutputTokens"], 256)
        self.assertNotIn("test-api-key", request.data.decode("utf-8"))

    def test_missing_api_key_raises_configuration_error(self):
        with self.settings(GEMINI_API_KEY=""):
            with patch("otak_aplikasi.radja.urllib.request.urlopen") as mock_urlopen:
                with self.assertRaises(radja.RadjaConfigError):
                    radja.generate_radja_reply("Halo")

        mock_urlopen.assert_not_called()

    def test_http_and_network_errors_become_service_errors(self):
        errors = [
            urllib.error.HTTPError(
                "https://example.invalid", 429, "Too Many Requests", {}, io.BytesIO(b"{}")
            ),
            urllib.error.URLError("tidak ada jaringan"),
            TimeoutError("timeout"),
        ]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                with patch(
                    "otak_aplikasi.radja.urllib.request.urlopen", side_effect=error
                ):
                    with self.assertRaises(radja.RadjaServiceError):
                        radja.generate_radja_reply("Halo")

    def test_malformed_or_empty_response_becomes_service_error(self):
        payloads = [
            FakeGeminiResponse(raw=b"bukan json"),
            FakeGeminiResponse(payload={"candidates": []}),
            FakeGeminiResponse(payload={"candidates": [{"content": {"parts": []}}]}),
        ]
        for response in payloads:
            with self.subTest(raw=response.raw[:20]):
                with patch(
                    "otak_aplikasi.radja.urllib.request.urlopen",
                    return_value=response,
                ):
                    with self.assertRaises(radja.RadjaServiceError):
                        radja.generate_radja_reply("Halo")


@override_settings(GEMINI_API_KEY="test-api-key")
class RadjaEndpointTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")
        self.url = reverse("radja_chat")

    def test_url_is_api_radja(self):
        self.assertEqual(self.url, "/api/radja/")

    def test_get_is_not_allowed(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 405)
        self.assertEqual(response["Allow"], "POST")
        self.assertIn("error", response.json())

    def test_invalid_json_and_validation_errors(self):
        invalid_bodies = [
            ("{", "application/json"),
            ("[]", "application/json"),
            (json.dumps({"message": ""}), "application/json"),
            (json.dumps({"message": "   "}), "application/json"),
            (json.dumps({"message": 123}), "application/json"),
            (json.dumps({"message": "x" * (radja.MAX_MESSAGE_LENGTH + 1)}), "application/json"),
            (json.dumps({"message": "Halo", "history": "bukan list"}), "application/json"),
        ]
        for body, content_type in invalid_bodies:
            with self.subTest(body=body[:60]):
                response = self.client.post(
                    self.url, data=body, content_type=content_type
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.json())

    def test_success_returns_reply(self):
        with patch(
            "otak_aplikasi.radja.generate_radja_reply", return_value="Halo dari Radja"
        ) as mocked:
            response = self.client.post(
                self.url,
                data=json.dumps(
                    {
                        "message": "  Halo Radja  ",
                        "history": [{"role": "user", "text": "Hai"}],
                    }
                ),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"reply": "Halo dari Radja"})
        mocked.assert_called_once_with(
            "Halo Radja", [{"role": "user", "text": "Hai"}]
        )

    def test_missing_key_returns_friendly_error(self):
        with self.settings(GEMINI_API_KEY=""):
            response = self.client.post(
                self.url,
                data=json.dumps({"message": "Halo"}),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("belum dikonfigurasi", response.json()["error"])

    def test_upstream_error_returns_friendly_error(self):
        with patch(
            "otak_aplikasi.radja.generate_radja_reply",
            side_effect=radja.RadjaServiceError("upstream"),
        ):
            response = self.client.post(
                self.url,
                data=json.dumps({"message": "Halo"}),
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("Maaf", response.json()["error"])

    def test_csrf_is_required(self):
        csrf_client = Client(
            HTTP_HOST="localhost", enforce_csrf_checks=True
        )
        response = csrf_client.post(
            self.url,
            data=json.dumps({"message": "Halo"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_rate_limit_blocks_after_twenty_posts(self):
        with patch(
            "otak_aplikasi.radja.generate_radja_reply", return_value="ok"
        ):
            statuses = [
                self.client.post(
                    self.url,
                    data=json.dumps({"message": "Halo"}),
                    content_type="application/json",
                ).status_code
                for _ in range(21)
            ]

        self.assertEqual(statuses[:20], [200] * 20)
        self.assertEqual(statuses[20], 429)


@override_settings(GEMINI_API_KEY="rahasia-yang-tidak-boleh-bocor")
class RadjaTemplateTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")
        kategori_ekskul = ektraCategory.objects.create(name="Olahraga")
        self.ekskul = ektra.objects.create(
            title="Futsal",
            pembina="Pak Pembina",
            lokasi="Lapangan",
            content="<p>Latihan rutin.</p>",
            jadwal="15.00 - 17.00",
            hari="Jumat",
            type_ektra="Pilihan",
            tahun=2026,
            category=kategori_ekskul,
        )
        self.jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak", kode_jurusan="RPL"
        )

    def _assert_radja_widget(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tanya Radja")
        self.assertContains(response, "data-radja-chat")
        self.assertContains(response, "css/radja-chat.css")
        self.assertContains(response, "js/radja-chat.js")
        self.assertNotContains(response, "rahasia-yang-tidak-boleh-bocor")

    def test_public_layout_pages_include_widget(self):
        for url in [
            reverse("home"),
            reverse("berita"),
            reverse("announcements"),
            reverse("kontak"),
        ]:
            with self.subTest(url=url):
                self._assert_radja_widget(self.client.get(url))

    def test_standalone_pages_include_widget(self):
        for url in [
            reverse("extracurricular"),
            reverse("extracurricular_detail", args=[self.ekskul.slug]),
            reverse("program_studi_detail", args=[self.jurusan.slug]),
        ]:
            with self.subTest(url=url):
                self._assert_radja_widget(self.client.get(url))
