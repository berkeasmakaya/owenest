from django.test import TestCase

from .testing import client_for


class CoreTests(TestCase):
    def test_health_is_public(self):
        self.assertEqual(client_for().get("/api/v1/health/").json(), {"status": "ok"})

    def test_errors_use_one_shape(self):
        body = client_for().get("/api/v1/nests/").json()
        self.assertEqual(set(body["error"]), {"code", "message", "fields"})
        self.assertEqual(body["error"]["code"], "not_authenticated")

    def test_browsable_api_is_disabled(self):
        response = client_for().get("/api/v1/health/", HTTP_ACCEPT="text/html")
        self.assertEqual(response.status_code, 406)
