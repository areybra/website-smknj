import io
import json
import urllib.error
from datetime import time, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import radja
from .models import (
    IdentitasSekolah,
    JadwalPelajaran,
    Jurusan,
    Kelas,
    Kompetensi,
    KontakSosial,
    Layanan,
    MataPelajaran,
    Pengumuman,
    RadjaChatLog,
    RadjaFaq,
    StaffDanGuru,
    StrukturSekolah,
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
        IdentitasSekolah.objects.all().delete()
        KontakSosial.objects.all().delete()

    def test_context_uses_school_data_and_strips_html(self):
        IdentitasSekolah.objects.create(
            nama="SMK Nurul Jadid",
            alamat="Jl. KH. Zaini Mun'im",
            nomer_telepon="+62 812-0000",
            email="info@example.sch.id",
        )
        kaprodi = StaffDanGuru.objects.create(
            nama="Bu Kaprodi",
            jabatan="Ketua Program Keahlian RPL",
            deskripsi="",
            pendidikan="S1",
        )
        jurusan = Jurusan.objects.create(
            nama="Rekayasa Perangkat Lunak",
            kode_jurusan="RPL",
            deskripsi_lengkap="<p>Belajar <strong>pemrograman</strong> aplikasi.</p>",
            kaprodi=kaprodi,
        )
        Kompetensi.objects.create(
            jurusan=jurusan,
            nama="Pemrograman Web",
            deskripsi="<p>Membuat <em>website</em>.</p>",
            tipe="Hard",
        )
        kategori_ekskul = ektraCategory.objects.create(name="Olahraga")
        pembina_ekskul = StaffDanGuru.objects.create(
            nama="Pak Pembina",
            jabatan="Guru Mata Pelajaran",
            deskripsi="",
            pendidikan="S1",
        )
        ektra.objects.create(
            title="Futsal",
            pembina=pembina_ekskul,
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
        self.assertIn("Bu Kaprodi", context)
        self.assertIn("Belajar pemrograman aplikasi.", context)
        self.assertIn("Pemrograman Web", context)
        self.assertIn("Membuat website.", context)
        self.assertIn("Futsal", context)
        self.assertIn("Pak Pembina", context)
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

    def test_section_identitas_dan_kontak_memakai_sumber_tunggal(self):
        IdentitasSekolah.objects.create(
            nama="Sekolah Uji",
            alamat=" Jl.  Uji ",
            desa="Desa",
            kecamatan="Kec",
            kota="Kota",
            nomer_telepon="+62 811",
            email="info@example.com",
            website="https://sekolah.example",
        )
        KontakSosial.objects.create(
            nama="WhatsApp",
            ikon="chat",
            url="https://wa.me/1",
            posisi=KontakSosial.Posisi.ATAS,
        )
        KontakSosial.objects.create(
            nama="Mati",
            ikon="link",
            url="https://example.com/mati",
            aktif=False,
        )
        KontakSosial.objects.create(
            nama="Instagram",
            ikon="photo_camera",
            url="https://instagram.com/uji",
            posisi=KontakSosial.Posisi.KANAN_ATAS,
        )

        identitas_section = radja._section_identitas()
        self.assertIn("Jl. Uji, Desa, Kec, Kota", identitas_section)
        self.assertIn("Telepon: +62 811", identitas_section)
        self.assertIn("Email: info@example.com", identitas_section)
        self.assertIn("Website: https://sekolah.example", identitas_section)

        kontak_section = radja._section_kontak()
        self.assertIn("Telepon: +62 811", kontak_section)
        self.assertIn("Email: info@example.com", kontak_section)
        self.assertIn("Website: https://sekolah.example", kontak_section)
        self.assertIn("Alamat: Jl. Uji, Desa, Kec, Kota", kontak_section)
        self.assertIn("- WhatsApp: https://wa.me/1", kontak_section)
        self.assertIn("- Instagram: https://instagram.com/uji", kontak_section)
        self.assertNotIn("Mati", kontak_section)
        self.assertLess(
            kontak_section.index("- WhatsApp"),
            kontak_section.index("- Instagram"),
        )

    def test_section_struktur_uses_canonical_jabatan_order(self):
        waka_kurikulum = StaffDanGuru.objects.create(
            nama="Waka Kurikulum",
            jabatan="Wakil Kepala Sekolah Bidang Kurikulum",
            deskripsi="",
            pendidikan="S1",
        )
        waka_hubin = StaffDanGuru.objects.create(
            nama="Waka HUBIN",
            jabatan="Wakil Kepala Sekolah Bidang HUBIN",
            deskripsi="",
            pendidikan="S1",
        )
        StrukturSekolah.objects.create(guru=waka_kurikulum)
        StrukturSekolah.objects.create(guru=waka_hubin)

        section = radja._section_struktur()

        self.assertLess(
            section.index("Waka HUBIN"),
            section.index("Waka Kurikulum"),
        )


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


@override_settings(
    GEMINI_API_KEY="test-api-key",
    RADJA_FAQ_MIN_ASK_COUNT=3,
    RADJA_FAQ_TTL_DAYS=7,
)
class RadjaFaqCacheTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")
        self.url = reverse("radja_chat")
        self.question = "Apa saja program keahlian di sekolah ini?"

    def post(self, message):
        return self.client.post(
            self.url,
            data=json.dumps({"message": message}),
            content_type="application/json",
        )

    def test_normalization_shares_key_and_excludes_short_messages(self):
        first_key, first_normalized = radja.faq_question_key(
            "  Apa saja PROGRAM keahlian?? "
        )
        second_key, second_normalized = radja.faq_question_key(
            "apa saja program keahlian"
        )

        self.assertEqual(first_normalized, "apa saja program keahlian")
        self.assertEqual(second_normalized, "apa saja program keahlian")
        self.assertIsNotNone(first_key)
        self.assertEqual(first_key, second_key)
        self.assertIsNone(radja.faq_question_key("Halo")[0])
        self.assertIsNone(radja.faq_question_key("RPL")[0])

    def test_repeated_question_uses_cache_after_threshold(self):
        reply_text = "**Program** [detail](/program-studi/)."
        with patch(
            "otak_aplikasi.radja.generate_radja_reply",
            return_value=reply_text,
        ) as mocked:
            responses = [self.post(self.question) for _ in range(4)]

        self.assertEqual([response.status_code for response in responses], [200] * 4)
        self.assertEqual(mocked.call_count, 3)
        self.assertTrue(
            all(response.json() == {"reply": reply_text} for response in responses)
        )
        entry = RadjaFaq.objects.get()
        self.assertEqual(entry.question, self.question)
        self.assertEqual(entry.ask_count, 3)
        self.assertEqual(entry.hit_count, 1)
        self.assertTrue(entry.is_cached)
        self.assertEqual(entry.answer, reply_text)

    def test_punctuation_and_case_variants_share_cached_answer(self):
        with override_settings(RADJA_FAQ_MIN_ASK_COUNT=2):
            with patch(
                "otak_aplikasi.radja.generate_radja_reply",
                return_value="Jawaban FAQ",
            ) as mocked:
                first = self.post("Apa saja program keahlian?")
                second = self.post("apa saja program keahlian?")
                third = self.post("APA SAJA PROGRAM KEAHLIAN!!!")

        self.assertEqual([first.status_code, second.status_code, third.status_code], [200] * 3)
        self.assertEqual(mocked.call_count, 2)
        self.assertEqual(third.json()["reply"], "Jawaban FAQ")
        entry = RadjaFaq.objects.get()
        self.assertEqual(entry.ask_count, 2)
        self.assertEqual(entry.hit_count, 1)

    def test_expired_cache_requests_fresh_answer(self):
        with override_settings(RADJA_FAQ_MIN_ASK_COUNT=1):
            with patch(
                "otak_aplikasi.radja.generate_radja_reply",
                return_value="Jawaban lama",
            ):
                self.post("Bagaimana cara menghubungi sekolah?")

            entry = RadjaFaq.objects.get()
            RadjaFaq.objects.filter(pk=entry.pk).update(
                updated_at=timezone.now() - timedelta(days=8)
            )

            with patch(
                "otak_aplikasi.radja.generate_radja_reply",
                return_value="Jawaban baru",
            ) as mocked:
                response = self.post("Bagaimana cara menghubungi sekolah?")

        mocked.assert_called_once()
        self.assertEqual(response.json()["reply"], "Jawaban baru")
        entry.refresh_from_db()
        self.assertEqual(entry.answer, "Jawaban baru")
        self.assertEqual(entry.ask_count, 2)
        self.assertEqual(entry.hit_count, 0)

    def test_inactive_entry_is_not_served_from_cache(self):
        key, _ = radja.faq_question_key(self.question)
        entry = RadjaFaq.objects.create(
            question=self.question,
            question_key=key,
            answer="Jawaban lama",
            ask_count=3,
            is_cached=True,
            is_active=False,
        )
        with patch(
            "otak_aplikasi.radja.generate_radja_reply",
            return_value="Jawaban baru",
        ) as mocked:
            response = self.post(self.question)

        mocked.assert_called_once()
        self.assertEqual(response.json()["reply"], "Jawaban baru")
        entry.refresh_from_db()
        self.assertEqual(entry.answer, "Jawaban baru")
        self.assertEqual(entry.hit_count, 0)
        self.assertFalse(entry.is_active)

    def test_short_question_is_never_cached(self):
        with override_settings(RADJA_FAQ_MIN_ASK_COUNT=1):
            with patch(
                "otak_aplikasi.radja.generate_radja_reply",
                return_value="Hai",
            ) as mocked:
                self.post("Halo")
                self.post("Halo")

        self.assertEqual(mocked.call_count, 2)
        self.assertEqual(RadjaFaq.objects.count(), 0)

    def test_failed_gemini_request_does_not_create_faq(self):
        with patch(
            "otak_aplikasi.radja.generate_radja_reply",
            side_effect=radja.RadjaServiceError("upstream"),
        ):
            response = self.post(self.question)

        self.assertEqual(response.status_code, 503)
        self.assertEqual(RadjaFaq.objects.count(), 0)


@override_settings(GEMINI_API_KEY="test-api-key")
class RadjaResearchLogTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST="localhost")
        self.url = reverse("radja_chat")

    def post(self, message, **extra):
        payload = {"message": message}
        payload.update(extra)
        return self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json",
        )

    def test_chat_log_is_saved_only_with_consent_and_has_no_identity_fields(self):
        with patch(
            "otak_aplikasi.radja.generate_radja_reply",
            return_value="Jawaban Radja",
        ):
            without = self.post("Apa visi sekolah?")
            refused = self.post("Apa visi sekolah?", consent=False)
            string_flag = self.post("Apa visi sekolah?", consent="true")
            accepted = self.post("Apa visi sekolah?", consent=True)

        self.assertEqual(
            [without.status_code, refused.status_code, string_flag.status_code, accepted.status_code],
            [200, 200, 200, 200],
        )
        log = RadjaChatLog.objects.get()
        self.assertEqual(log.question, "Apa visi sekolah?")
        self.assertEqual(log.answer, "Jawaban Radja")
        self.assertEqual(
            {field.name for field in RadjaChatLog._meta.fields},
            {"id", "question", "answer", "created_at"},
        )

    def test_cached_reply_with_consent_is_also_logged(self):
        with override_settings(RADJA_FAQ_MIN_ASK_COUNT=1):
            with patch(
                "otak_aplikasi.radja.generate_radja_reply",
                return_value="Jawaban FAQ",
            ) as mocked:
                first = self.post("Apa saja program keahlian?", consent=True)
                second = self.post("Apa saja program keahlian?", consent=True)

        self.assertEqual([first.status_code, second.status_code], [200, 200])
        self.assertEqual(mocked.call_count, 1)
        self.assertEqual(RadjaChatLog.objects.count(), 2)
        entry = RadjaFaq.objects.get()
        self.assertEqual(entry.hit_count, 1)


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
        pembina = StaffDanGuru.objects.create(
            nama="Pak Pembina",
            jabatan="Guru Mata Pelajaran",
            deskripsi="",
            pendidikan="S1",
        )
        self.ekskul = ektra.objects.create(
            title="Futsal",
            pembina=pembina,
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
        self.assertContains(response, "Asisten Informasi SMK Nurul Jadid")
        self.assertContains(response, "data-radja-consent")
        self.assertContains(response, "riset kebutuhan pengguna")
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
