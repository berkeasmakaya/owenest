from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.nests.models import Membership, Nest

from .balances import simplify_debts, split_equally


class SplitTests(TestCase):
    def test_leftover_cents_go_to_first_users(self):
        shares = split_equally(Decimal("100.00"), [1, 2, 3])
        self.assertEqual(shares, {1: Decimal("33.34"), 2: Decimal("33.33"), 3: Decimal("33.33")})
        self.assertEqual(sum(shares.values()), Decimal("100.00"))

    def test_simplify_uses_few_transfers(self):
        net = {1: Decimal("60"), 2: Decimal("-30"), 3: Decimal("-30")}
        transfers = simplify_debts(net)
        self.assertEqual(len(transfers), 2)
        self.assertTrue(all(t["to"] == 1 for t in transfers))


class NestFlowTests(TestCase):
    def setUp(self):
        self.ali = User.objects.create_user("ali", password="x")
        self.berk = User.objects.create_user("berk", password="x", iban="TR00 0000 0000 0000 0000 0000 00")
        self.outsider = User.objects.create_user("eve", password="x")
        self.nest = Nest.objects.create(name="Ev", created_by=self.berk)
        Membership.objects.create(nest=self.nest, user=self.ali)
        Membership.objects.create(nest=self.nest, user=self.berk)
        self.client = APIClient()
        self.client.force_authenticate(self.berk)

    def balances(self):
        return self.client.get(f"/api/nests/{self.nest.id}/balances/").json()

    def test_rent_then_settle(self):
        url = f"/api/nests/{self.nest.id}/expenses/"
        res = self.client.post(url, {"title": "Kira", "amount": "20000.00", "paid_by": self.berk.id}, format="json")
        self.assertEqual(res.status_code, 201, res.content)

        transfer = self.balances()["transfers"][0]
        self.assertEqual(transfer["from"]["id"], self.ali.id)
        self.assertEqual(transfer["amount"], "10000.00")
        self.assertEqual(transfer["to"]["iban"], "TR000000000000000000000000")

        self.client.post(
            f"/api/nests/{self.nest.id}/settlements/",
            {"from_user": self.ali.id, "to_user": self.berk.id, "amount": "10000.00"},
            format="json",
        )
        self.assertEqual(self.balances()["transfers"], [])

    def test_custom_shares_must_add_up(self):
        res = self.client.post(
            f"/api/nests/{self.nest.id}/expenses/",
            {
                "title": "Fatura", "amount": "300.00", "paid_by": self.ali.id,
                "custom_shares": [{"user": self.ali.id, "amount": "100"}, {"user": self.berk.id, "amount": "100"}],
            },
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_outsider_cannot_see_nest(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(f"/api/nests/{self.nest.id}/expenses/").status_code, 404)
