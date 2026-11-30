from django.test import TestCase

from apps.core.testing import client_for, make_user


class LedgerTests(TestCase):
    def setUp(self):
        self.user = make_user("berk")
        self.client = client_for(self.user)

    def add(self, **data):
        payload = {"kind": "expense", "amount": "100.00", "date": "2026-11-10", **data}
        return self.client.post("/api/v1/ledger/transactions/", payload, format="json")

    def test_summary_groups_by_currency(self):
        self.add(kind="income", amount="30000.00")
        self.add(amount="12500.50")
        self.add(amount="40.00", currency="EUR")
        summary = self.client.get("/api/v1/ledger/transactions/summary/?month=2026-11").json()
        self.assertEqual(
            summary,
            [
                {"currency": "EUR", "income": "0.00", "expense": "40.00", "net": "-40.00"},
                {"currency": "TRY", "income": "30000.00", "expense": "12500.50", "net": "17499.50"},
            ],
        )

    def test_month_filter_validates(self):
        self.assertEqual(self.client.get("/api/v1/ledger/transactions/?month=2026-13").status_code, 400)
        self.assertEqual(self.client.get("/api/v1/ledger/transactions/?month=abc").status_code, 400)

    def test_rejects_zero_and_sub_cent(self):
        self.assertEqual(self.add(amount="0").status_code, 400)
        self.assertEqual(self.add(amount="1.001").status_code, 400)

    def test_transactions_are_private(self):
        tx = self.add().json()
        other = client_for(make_user("ali"))
        self.assertEqual(other.get(f"/api/v1/ledger/transactions/{tx['id']}/").status_code, 404)
        self.assertEqual(other.get("/api/v1/ledger/transactions/").json()["results"], [])
