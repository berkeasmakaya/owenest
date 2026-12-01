from django.test import TestCase, override_settings

from .testing import client_for


class CoreTests(TestCase):
    def test_health_is_public(self):
        self.assertEqual(client_for().get("/api/v1/health/").json(), {"status": "ok"})

    @override_settings(ALLOWED_HOSTS=["owenest.com"], SECURE_SSL_REDIRECT=True)
    def test_health_answers_container_probes_in_production(self):
        response = client_for().get("/api/v1/health/", HTTP_HOST="127.0.0.1:8000")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(client_for().get("/api/v1/nests/", HTTP_HOST="127.0.0.1").status_code, 400)

    def test_errors_use_one_shape(self):
        body = client_for().get("/api/v1/nests/").json()
        self.assertEqual(set(body["error"]), {"code", "message", "fields"})
        self.assertEqual(body["error"]["code"], "not_authenticated")

    def test_browsable_api_is_disabled(self):
        response = client_for().get("/api/v1/auth/csrf/", HTTP_ACCEPT="text/html")
        self.assertEqual(response.status_code, 406)
