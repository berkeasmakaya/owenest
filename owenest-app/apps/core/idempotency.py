from functools import wraps

from django.core.cache import cache
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .exceptions import Conflict

TTL = 60 * 60 * 24


def idempotent(view_method):
    """Replays the first response for a repeated Idempotency-Key."""

    @wraps(view_method)
    def wrapper(self, request, *args, **kwargs):
        key = request.headers.get("Idempotency-Key")
        if not key:
            return view_method(self, request, *args, **kwargs)
        if len(key) > 100:
            raise ValidationError({"idempotency_key": ["Anahtar çok uzun."]})

        cache_key = f"idem:{request.user.pk}:{request.path}:{key}"
        if (cached := cache.get(cache_key)) is not None:
            return Response(cached["data"], status=cached["status"], headers={"Idempotent-Replayed": "true"})
        if not cache.add(f"{cache_key}:lock", 1, 30):
            raise Conflict("Aynı istek zaten işleniyor.")
        try:
            response = view_method(self, request, *args, **kwargs)
        finally:
            cache.delete(f"{cache_key}:lock")
        if 200 <= response.status_code < 300:
            cache.set(cache_key, {"data": response.data, "status": response.status_code}, TTL)
        return response

    return wrapper
