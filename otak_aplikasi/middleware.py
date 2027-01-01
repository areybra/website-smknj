import hashlib
import re
import time
from urllib.parse import urlsplit, urlunsplit

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, HttpResponsePermanentRedirect
from django.middleware.gzip import GZipMiddleware
from django.urls import reverse


class RateLimitMiddleware:
    """Fixed-window POST limiter for the few endpoints that accept user input.

    Keyed by IP + path so one noisy form cannot lock out another. Cache is
    per-process LocMemCache; behind multiple workers the limit is per worker.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST":
            response = self._reject_if_limited(request)
            if response is not None:
                return response
        return self.get_response(request)

    def _reject_if_limited(self, request):
        rules = getattr(settings, "RATE_LIMIT_RULES", {})
        rule = rules.get(request.path_info)
        if not rule:
            return None

        limit, window = rule
        ip = request.META.get("REMOTE_ADDR", "unknown")
        bucket = int(time.time() // window)
        digest = hashlib.sha256(f"{ip}|{request.path_info}|{bucket}".encode()).hexdigest()
        key = f"ratelimit:{digest}"

        if cache.add(key, 1, window):
            count = 1
        else:
            try:
                count = cache.incr(key)
            except ValueError:
                cache.add(key, 1, window)
                count = 1

        if count <= limit:
            return None

        response = HttpResponse(
            "Terlalu banyak percobaan. Silakan coba lagi nanti.",
            status=429,
            content_type="text/plain; charset=utf-8",
        )
        response["Retry-After"] = str(window)
        return response


class LegacyRedirectMiddleware:
    """Alihkan URL Laravel lama ke halaman Django yang setara dengan 301."""

    EXACT_REDIRECTS = {
        "/profil-smknj": "/profil-sekolah/",
        "/visi-misi-smknj": "/profil-sekolah/#visi-misi",
        "/identitas-smknj": "/profil-sekolah/",
        "/program-keahlian": "/program-studi/",
        "/galeri-foto": "/",
        "/galeri-video": "/#filosofi",
        "/daftar-berita": "/berita/",
        "/kontak": "/kontak/",
        "/daftar-dokumen-smknj": "/pengumuman/",
        "/pengumuman-berbagai-informasi-smknj": "/pengumuman/",
        "/spmb-smknj": "https://psb.nuruljadid.net/",
        "/informasi-kelulusan": "/pengumuman/",
        "/cek-kelulusan": "/pengumuman/",
    }
    DETAIL_BERITA_RE = re.compile(r"^/detail-berita/(\d+)/?$")
    PROGRAM_KEAHLIAN_RE = re.compile(r"^/program-keahlian/(\d+)/?$")
    DOWNLOAD_SKL_RE = re.compile(r"^/download/skl/\d+/?$")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method in ("GET", "HEAD"):
            target = self._legacy_target(request.path_info)
            if target:
                return HttpResponsePermanentRedirect(
                    self._with_query(target, request.META.get("QUERY_STRING", ""))
                )
        return self.get_response(request)

    def _legacy_target(self, path):
        normalized = path.rstrip("/") or "/"
        target = self.EXACT_REDIRECTS.get(normalized)
        if target and path != target:
            return target

        match = self.DETAIL_BERITA_RE.match(path)
        if match:
            from .models import news

            item = news.objects.filter(pk=match.group(1)).only("slug").first()
            if item and item.slug:
                return reverse("news_detail", args=[item.slug])
            return "/berita/"

        match = self.PROGRAM_KEAHLIAN_RE.match(path)
        if match:
            from .models import Jurusan

            item = Jurusan.objects.filter(pk=match.group(1)).only("slug").first()
            if item and item.slug:
                return reverse("program_studi_detail", args=[item.slug])
            return "/program-studi/"

        if self.DOWNLOAD_SKL_RE.match(path):
            return "/pengumuman/"

        return None

    @staticmethod
    def _with_query(target, query_string):
        if not query_string:
            return target
        parts = urlsplit(target)
        query = f"{parts.query}&{query_string}" if parts.query else query_string
        return urlunsplit(parts._replace(query=query))


class GZipSkipMediaMiddleware(GZipMiddleware):
    """GZip respons teks, tetapi lewati media biner dan path /media/.

    Django GZipMiddleware juga membungkus FileResponse streaming sehingga
    gambar/video media ikut ter-gzip dan ukurannya membengkak. Respons HTML,
    CSS, dan JS tetap diproses seperti biasa.
    """

    SKIP_PATH_PREFIXES = ("/media/",)
    BINARY_CONTENT_TYPE_PREFIXES = (
        "image/",
        "video/",
        "audio/",
        "font/",
        "application/octet-stream",
        "application/pdf",
        "application/zip",
        "application/gzip",
    )

    def process_response(self, request, response):
        if request.path_info.startswith(self.SKIP_PATH_PREFIXES):
            return response
        disposition = (response.get("Content-Disposition") or "").lstrip().lower()
        if disposition.startswith("attachment"):
            return response
        content_type = (response.get("Content-Type") or "").lower()
        is_svg = content_type.startswith("image/svg+xml")
        if not is_svg and content_type.startswith(self.BINARY_CONTENT_TYPE_PREFIXES):
            return response
        return super().process_response(request, response)
