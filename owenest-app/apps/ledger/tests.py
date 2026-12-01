from django.test import TestCase

from apps.core.testing import client_for, make_nest, make_user


class LedgerTests(TestCase):
    def setUp(self):
        self.user = make_user("berk")
        self.client = client_for(self.user)

    def add(self, **data):
        payload = {"kind": "expense", "amount": "100.00", "category": "food", "date": "2026-11-10", **data}
        return self.client.post("/api/v1/ledger/transactions/", payload, format="json")

    def overview(self, month="2026-11"):
        return self.client.get(f"/api/v1/ledger/overview/?month={month}").json()

    def test_category_must_match_kind(self):
        self.assertEqual(self.add(category="salary").status_code, 400)
        self.assertEqual(self.add(kind="income", category="food").status_code, 400)
        self.assertEqual(self.add(kind="income", category="salary").status_code, 201)
        self.assertEqual(self.add(category="nonsense").status_code, 400)

    def test_overview_totals_per_currency(self):
        self.add(kind="income", category="salary", amount="30000.00")
        self.add(category="rent", amount="12500.50")
        self.add(category="food", amount="40.00", currency="EUR")
        self.add(category="food", amount="99.00", date="2026-10-31")  # other month
        data = self.overview()
        self.assertEqual([c["currency"] for c in data["currencies"]], ["TRY", "EUR"])
        tr = data["currencies"][0]
        self.assertEqual((tr["income"], tr["expense"], tr["net"]), ("30000.00", "12500.50", "17499.50"))
        self.assertEqual(data["days"], 30)
        self.assertEqual(tr["cumulative"][9], "12500.50")
        self.assertEqual(tr["cumulative"][-1], "12500.50")

    def test_group_shares_count_in_the_expense_month_and_currency(self):
        ali = make_user("ali")
        nest = make_nest(ali, self.user, currency="EUR")
        client_for(ali).post(
            f"/api/v1/nests/{nest.id}/expenses/",
            {
                "title": "Otel",
                "category": "travel",
                "amount": "300.00",
                "date": "2026-11-05",
                "payers": [{"user": ali.id}],
                "split": {"method": "equal", "participants": [ali.id, self.user.id]},
            },
            format="json",
        )
        eur = next(c for c in self.overview()["currencies"] if c["currency"] == "EUR")
        self.assertEqual((eur["group_expense"], eur["own_expense"], eur["expense"]), ("150.00", "0.00", "150.00"))
        self.assertEqual(
            eur["categories"][0],
            {"category": "travel", "own": "0.00", "group": "150.00", "total": "150.00", "budget": None},
        )
        rows = self.client.get("/api/v1/ledger/group-shares/?month=2026-11").json()
        self.assertEqual([(r["title"], r["amount"], r["nest_name"]) for r in rows], [("Otel", "150.00", "Ev")])
        self.assertEqual(self.client.get("/api/v1/ledger/group-shares/?month=2026-10").json(), [])

    def test_never_includes_other_peoples_shares(self):
        ali, can = make_user("ali"), make_user("can")
        nest = make_nest(ali, can)
        client_for(ali).post(
            f"/api/v1/nests/{nest.id}/expenses/",
            {
                "title": "Kira",
                "amount": "100.00",
                "date": "2026-11-01",
                "payers": [{"user": ali.id}],
                "split": {"method": "equal", "participants": [ali.id, can.id]},
            },
            format="json",
        )
        self.assertEqual(self.overview()["currencies"], [])
        self.assertEqual(self.client.get("/api/v1/ledger/group-shares/?month=2026-11").json(), [])

    def test_budgets_replace_and_show_in_overview(self):
        url = "/api/v1/ledger/budgets/"
        body = {
            "currency": "TRY",
            "items": [{"category": "", "amount": "20000"}, {"category": "food", "amount": "3000"}],
        }
        self.assertEqual(self.client.put(url, body, format="json").status_code, 204)
        self.add(category="food", amount="500.00")
        tr = self.overview()["currencies"][0]
        self.assertEqual(tr["budget"], "20000.00")
        self.assertEqual(next(c for c in tr["categories"] if c["category"] == "food")["budget"], "3000.00")
        # Replacing drops budgets not sent again.
        self.client.put(url, {"currency": "TRY", "items": [{"category": "food", "amount": None}]}, format="json")
        self.assertIsNone(self.overview()["currencies"][0]["budget"])
        self.assertEqual(
            self.client.put(
                url, {"currency": "TRY", "items": [{"category": "salary", "amount": "1"}]}, format="json"
            ).status_code,
            400,
        )

    def test_month_filter_validates(self):
        self.assertEqual(self.client.get("/api/v1/ledger/overview/?month=2026-13").status_code, 400)
        self.assertEqual(self.client.get("/api/v1/ledger/transactions/?month=abc").status_code, 400)

    def test_rejects_zero_and_sub_cent(self):
        self.assertEqual(self.add(amount="0").status_code, 400)
        self.assertEqual(self.add(amount="1.001").status_code, 400)

    def test_transactions_are_private(self):
        tx = self.add().json()
        other = client_for(make_user("ali"))
        self.assertEqual(other.get(f"/api/v1/ledger/transactions/{tx['id']}/").status_code, 404)
        self.assertEqual(other.delete(f"/api/v1/ledger/transactions/{tx['id']}/").status_code, 404)
        self.assertEqual(other.get("/api/v1/ledger/transactions/").json()["results"], [])
