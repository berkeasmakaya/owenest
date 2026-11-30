from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.core.testing import VALID_IBAN, client_for, make_nest, make_user

from .validators import validate_iban


class IbanTests(TestCase):
    def test_valid_iban_with_spaces(self):
        validate_iban("TR33 0006 1005 1978 6457 8413 26")

    def test_wrong_checksum_rejected(self):
        with self.assertRaises(ValidationError):
            validate_iban("TR330006100519786457841327")

    def test_wrong_length_rejected(self):
        with self.assertRaises(ValidationError):
            validate_iban("TR33000610051978645784132")


class AuthTests(TestCase):
    def setUp(self):
        cache.clear()

    def register(self, **data):
        payload = {"username": "berke", "email": "Berke@Example.com", "password": "Uzun-sifre-42", **data}
        return client_for().post("/api/v1/auth/register/", payload, format="json")

    def test_register_normalizes_email_and_logs_in(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["email"], "berke@example.com")

    def test_duplicate_username_and_email_are_case_insensitive(self):
        self.register()
        self.assertEqual(self.register(username="BERKE", email="other@example.com").status_code, 400)
        self.assertEqual(self.register(username="other", email="BERKE@example.com").status_code, 400)

    def test_weak_password_rejected(self):
        self.assertEqual(self.register(password="12345678").status_code, 400)

    def test_login_with_email_or_username(self):
        make_user("ali")
        client = client_for()
        for identifier in ["ali", "ALI", "ali@example.com"]:
            response = client.post(
                "/api/v1/auth/login/", {"username": identifier, "password": "Str0ng-pass!"}, format="json"
            )
            self.assertEqual(response.status_code, 200, identifier)

    def test_login_is_throttled(self):
        client = client_for()
        codes = [
            client.post("/api/v1/auth/login/", {"username": "x", "password": "y"}, format="json").status_code
            for _ in range(11)
        ]
        self.assertEqual(codes[-1], 429)

    def test_profile_rejects_bad_iban(self):
        user = make_user("ali")
        response = client_for(user).patch("/api/v1/auth/me/", {"iban": "TR000"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("iban", response.json()["error"]["fields"])

    def test_change_password_requires_current(self):
        user = make_user("ali")
        client = client_for(user)
        bad = client.post(
            "/api/v1/auth/password/", {"current_password": "wrong", "new_password": "Yeni-sifre-99"}, format="json"
        )
        self.assertEqual(bad.status_code, 400)
        ok = client.post(
            "/api/v1/auth/password/",
            {"current_password": "Str0ng-pass!", "new_password": "Yeni-sifre-99"},
            format="json",
        )
        self.assertEqual(ok.status_code, 204)

    def test_members_never_see_each_others_email(self):
        ali, berk = make_user("ali", iban=VALID_IBAN), make_user("berk")
        nest = make_nest(ali, berk)
        body = client_for(berk).get(f"/api/v1/nests/{nest.id}/").json()
        self.assertNotIn("ali@example.com", str(body))
        self.assertIn(VALID_IBAN, str(body))
