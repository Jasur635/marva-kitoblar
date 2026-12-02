"""Oddiy so'rovlar chegarasi (spam va parol tanlashdan himoya)."""
from django.conf import settings
from django.core.cache import cache


def client_ip(request) -> str:
    if getattr(settings, "USE_X_REAL_IP", False):
        real_ip = request.META.get("HTTP_X_REAL_IP")
        if real_ip:
            return real_ip.strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def is_rate_limited(key: str, limit: int, window_seconds: int) -> bool:
    """Har chaqiruvda hisoblagichni oshiradi; chegaradan oshsa True qaytaradi."""
    cache_key = f"ratelimit:{key}"
    if cache.add(cache_key, 1, window_seconds):
        return False
    try:
        count = cache.incr(cache_key)
    except ValueError:  # kalit shu orada eskirgan
        cache.set(cache_key, 1, window_seconds)
        return False
    return count > limit
