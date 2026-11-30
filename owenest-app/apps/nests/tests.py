from django.core.cache import cache
from django.test import TestCase

from apps.core.testing import client_for, make_nest, make_user

from .models import Membership


class NestPermissionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner, self.member, self.outsider = make_user("owner"), make_user("member"), make_user("eve")
        self.nest = make_nest(self.owner, self.member)
        self.url = f"/api/v1/nests/{self.nest.id}/"

    def test_creator_becomes_owner(self):
        response = client_for(self.owner).post(
            "/api/v1/nests/", {"name": "Gezi", "kind": "event", "currency": "EUR"}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["owner_id"], self.owner.id)

    def test_member_cannot_rename_or_delete(self):
        client = client_for(self.member)
        self.assertEqual(client.patch(self.url, {"name": "X"}, format="json").status_code, 403)
        self.assertEqual(client.delete(self.url).status_code, 403)
        self.assertEqual(client.post(f"{self.url}rotate_invite/").status_code, 403)

    def test_owner_can_rename_and_rotate(self):
        client = client_for(self.owner)
        self.assertEqual(client.patch(self.url, {"name": "Yeni ev"}, format="json").status_code, 200)
        old = self.nest.invite_code
        self.assertNotEqual(client.post(f"{self.url}rotate_invite/").json()["invite_code"], old)

    def test_outsider_gets_404_everywhere(self):
        client = client_for(self.outsider)
        for path in ["", "balances/", "expenses/", "settlements/"]:
            self.assertEqual(client.get(f"{self.url}{path}").status_code, 404, path)
        self.assertEqual(client.get("/api/v1/nests/").json(), [])

    def test_join_with_code(self):
        response = client_for(self.outsider).post(
            "/api/v1/nests/join/", {"invite_code": self.nest.invite_code}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Membership.objects.filter(nest=self.nest, user=self.outsider, role="member").exists())

    def test_join_is_throttled(self):
        client = client_for(self.outsider)
        codes = [
            client.post("/api/v1/nests/join/", {"invite_code": "nope"}, format="json").status_code for _ in range(21)
        ]
        self.assertEqual(codes[:20], [404] * 20)
        self.assertEqual(codes[-1], 429)

    def test_currency_locked_after_first_expense(self):
        client = client_for(self.owner)
        expense = {
            "title": "Kira",
            "amount": "100.00",
            "payers": [{"user": self.owner.id}],
            "split": {"method": "equal", "participants": [self.owner.id, self.member.id]},
        }
        self.assertEqual(client.post(f"{self.url}expenses/", expense, format="json").status_code, 201)
        self.assertEqual(client.patch(self.url, {"currency": "EUR"}, format="json").status_code, 400)
