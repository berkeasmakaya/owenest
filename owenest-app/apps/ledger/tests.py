from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.core.testing import client_for, make_nest, make_user

from .models import Plan, Transaction, add_months
from .services import run_plan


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


class PlanTests(TestCase):
    def setUp(self):
        self.user = make_user("berk")
        self.client = client_for(self.user)
        self.today = timezone.localdate()

    def plan(self, **data):
        payload = {
            "kind": "expense",
            "category": "tech",
            "amount": "6000.00",
            "start_date": self.today.isoformat(),
            **data,
        }
        return self.client.post("/api/v1/ledger/plans/", payload, format="json")

    def test_future_dated_transaction_is_rejected(self):
        tomorrow = self.today + timedelta(days=1)
        payload = {"kind": "expense", "amount": "10.00", "category": "food", "date": tomorrow.isoformat()}
        res = self.client.post("/api/v1/ledger/transactions/", payload, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("date", res.json()["error"]["fields"])

    def test_installments_split_and_only_due_ones_exist(self):
        start = add_months(self.today, -2)
        res = self.plan(title="USB hub", amount="1000.00", count=3, start_date=start.isoformat())
        self.assertEqual(res.status_code, 201)
        txs = list(Transaction.objects.order_by("seq"))
        self.assertEqual([t.seq for t in txs], [1, 2, 3])
        self.assertEqual([t.amount_minor for t in txs], [33334, 33333, 33333])
        self.assertTrue(all(t.title == "USB hub" and t.date <= self.today for t in txs))
        plan = Plan.objects.get()
        self.assertFalse(plan.active)
        listed = self.client.get("/api/v1/ledger/transactions/").json()["results"]
        self.assertEqual({r["repeat"]["count"] for r in listed}, {3})

    def test_monthly_plan_runs_each_month_and_skips_paused_months(self):
        self.plan(kind="income", category="salary", amount="30000.00")
        plan = Plan.objects.get()
        self.assertEqual((plan.done, Transaction.objects.count()), (1, 1))
        later = add_months(self.today, 1)
        self.assertEqual(run_plan(plan.pk, later), 1)
        self.client.patch(f"/api/v1/ledger/plans/{plan.pk}/", {"active": False}, format="json")
        Plan.objects.filter(pk=plan.pk).update(next_run=add_months(self.today, -3))
        self.client.patch(f"/api/v1/ledger/plans/{plan.pk}/", {"active": True}, format="json")
        plan.refresh_from_db()
        self.assertGreaterEqual(plan.next_run, self.today)

    def test_future_start_creates_nothing_yet(self):
        self.plan(count=6, start_date=(self.today + timedelta(days=10)).isoformat())
        self.assertEqual(Transaction.objects.count(), 0)

    def test_installments_only_for_expenses(self):
        self.assertEqual(self.plan(kind="income", category="salary", count=3).status_code, 400)

    def test_plans_are_private(self):
        self.plan(count=3)
        other = client_for(make_user("ali"))
        self.assertEqual(other.get("/api/v1/ledger/plans/").json(), [])
        pk = Plan.objects.get().pk
        self.assertEqual(other.delete(f"/api/v1/ledger/plans/{pk}/").status_code, 404)

    def test_deleting_plan_keeps_transactions(self):
        self.plan(count=3)
        self.client.delete(f"/api/v1/ledger/plans/{Plan.objects.get().pk}/")
        self.assertEqual(Transaction.objects.count(), 1)
