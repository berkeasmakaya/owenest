from decimal import Decimal

from django.test import TestCase

from apps.core.testing import VALID_IBAN, client_for, make_nest, make_user

from .balances import simplify_debts, split_equally


class SplitTests(TestCase):
    def test_leftover_cents_go_to_first_users(self):
        shares = split_equally(Decimal("100.00"), [1, 2, 3])
        self.assertEqual(shares, {1: Decimal("33.34"), 2: Decimal("33.33"), 3: Decimal("33.33")})

    def test_simplify_uses_few_transfers(self):
        transfers = simplify_debts({1: Decimal("60"), 2: Decimal("-30"), 3: Decimal("-30")})
        self.assertEqual(len(transfers), 2)
        self.assertTrue(all(t["to"] == 1 for t in transfers))


class ExpenseFlowTests(TestCase):
    def setUp(self):
        self.berk = make_user("berk", iban=VALID_IBAN)
        self.ali = make_user("ali")
        self.nest = make_nest(self.berk, self.ali)
        self.base = f"/api/v1/nests/{self.nest.id}"

    def add_expense(self, user, **data):
        payload = {"title": "Kira", "amount": "20000.00", "paid_by": self.berk.id, **data}
        return client_for(user).post(f"{self.base}/expenses/", payload, format="json")

    def test_rent_then_settle(self):
        self.assertEqual(self.add_expense(self.berk).status_code, 201)
        transfer = client_for(self.ali).get(f"{self.base}/balances/").json()["transfers"][0]
        self.assertEqual((transfer["from"]["id"], transfer["amount"]), (self.ali.id, "10000.00"))
        self.assertEqual(transfer["to"]["iban"], VALID_IBAN)

        paid = client_for(self.ali).post(
            f"{self.base}/settlements/",
            {"from_user": self.ali.id, "to_user": self.berk.id, "amount": "10000.00"},
            format="json",
        )
        self.assertEqual(paid.status_code, 201)
        self.assertEqual(client_for(self.ali).get(f"{self.base}/balances/").json()["transfers"], [])

    def test_zero_amount_rejected(self):
        self.assertEqual(self.add_expense(self.berk, amount="0").status_code, 400)

    def test_custom_shares_must_add_up(self):
        shares = [{"user": self.ali.id, "amount": "100"}, {"user": self.berk.id, "amount": "100"}]
        self.assertEqual(self.add_expense(self.ali, amount="300.00", custom_shares=shares).status_code, 400)

    def test_only_creator_or_owner_can_edit(self):
        expense_id = self.add_expense(self.ali).json()["id"]
        carol = make_user("carol")
        self.nest.memberships.create(user=carol)
        url = f"{self.base}/expenses/{expense_id}/"
        self.assertEqual(client_for(carol).patch(url, {"title": "X"}, format="json").status_code, 403)
        self.assertEqual(client_for(carol).delete(url).status_code, 403)
        self.assertEqual(client_for(self.ali).patch(url, {"title": "Kira Aralık"}, format="json").status_code, 200)
        self.assertEqual(client_for(self.berk).delete(url).status_code, 204)

    def test_third_party_cannot_record_settlement(self):
        carol = make_user("carol")
        self.nest.memberships.create(user=carol)
        response = client_for(carol).post(
            f"{self.base}/settlements/",
            {"from_user": self.ali.id, "to_user": self.berk.id, "amount": "5.00"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_payer_must_be_member(self):
        outsider = make_user("eve")
        self.assertEqual(self.add_expense(self.berk, paid_by=outsider.id).status_code, 400)
