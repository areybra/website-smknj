import hashlib
import time

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse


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
