from django.db import connection
from django.http import JsonResponse

HEALTH_PATH = "/api/v1/health/"


class HealthCheckMiddleware:
    """Answers container probes before host and HTTPS checks."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == HEALTH_PATH and request.method == "GET":
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            return JsonResponse({"status": "ok"})
        return self.get_response(request)
