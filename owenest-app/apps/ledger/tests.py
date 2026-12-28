from datetime import date, timedelta

from django.test import TestCase
from django.utils import timezone

from apps.core.testing import client_for, make_nest, make_user

from .cards import closing_for, due_for
from .cash import daily_flows
from .models import Card, Plan, Transaction, add_months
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


class DebtTests(TestCase):
    def setUp(self):
        self.berk, self.berkay = make_user("berk"), make_user("berkay")
        self.nest = make_nest(self.berkay, self.berk)
        self.client = client_for(self.berk)

    def expense(self, title, amount, date):
        body = {
            "title": title,
            "amount": amount,
            "date": date,
            "payers": [{"user": self.berkay.id}],
            "split": {"method": "equal", "participants": [self.berk.id, self.berkay.id]},
        }
        res = client_for(self.berkay).post(f"/api/v1/nests/{self.nest.id}/expenses/", body, format="json")
        self.assertEqual(res.status_code, 201, res.content)

    def pay(self, amount, by=None):
        body = {"from_user": self.berk.id, "to_user": self.berkay.id, "amount": amount}
        res = client_for(by or self.berk).post(f"/api/v1/nests/{self.nest.id}/settlements/", body, format="json")
        self.assertEqual(res.status_code, 201, res.content)

    def debts(self, user=None, **q):
        query = "&".join(f"{k}={v}" for k, v in q.items())
        return client_for(user or self.berk).get(f"/api/v1/ledger/debts/?{query}").json()

    def test_rent_is_a_debt_until_paid(self):
        self.expense("Kira", "16000.00", "2026-11-01")
        mine = self.debts()["items"]
        self.assertEqual(
            [(i["kind"], i["title"], i["amount"], i["people"]) for i in mine], [("debt", "Kira", "8000.00", ["berkay"])]
        )
        theirs = self.debts(self.berkay)["items"]
        self.assertEqual([(i["kind"], i["amount"], i["people"]) for i in theirs], [("credit", "8000.00", ["berk"])])
        self.pay("8000.00", by=self.berkay)  # the receiver can mark it paid
        self.assertEqual(self.debts()["items"], [])
        self.assertEqual(self.debts(self.berkay)["items"], [])

    def test_payments_clear_the_oldest_items_first(self):
        self.expense("Kira", "16000.00", "2026-10-01")
        self.expense("Kira", "16000.00", "2026-11-01")
        self.expense("Market", "300.00", "2026-11-05")
        self.pay("10000.00")
        items = self.debts()["items"]
        self.assertEqual([(i["date"], i["amount"], i["full"]) for i in items], [
            ("2026-11-05", "150.00", "150.00"),
            ("2026-11-01", "6000.00", "8000.00"),
        ])  # fmt: skip
        self.assertEqual(self.debts()["totals"], {"TRY": {"credit": "0.00", "debt": "6150.00"}})

    def test_nest_filter(self):
        self.expense("Kira", "16000.00", "2026-11-01")
        other = make_nest(self.berk, make_user("ali"))
        self.assertEqual(self.debts(nest=other.id)["items"], [])
        self.assertEqual(len(self.debts(nest=self.nest.id)["items"]), 1)

    def test_personal_loans(self):
        body = {"direction": "lent", "person": "Ahmet", "amount": "2000.00", "date": "2026-11-20"}
        loan = self.client.post("/api/v1/ledger/loans/", body, format="json").json()
        self.client.post(
            "/api/v1/ledger/loans/", {**body, "direction": "borrowed", "person": "Can", "amount": "500"}, format="json"
        )
        data = self.debts()
        self.assertEqual(data["totals"]["TRY"], {"credit": "2000.00", "debt": "500.00"})
        today = timezone.localdate().isoformat()
        self.client.patch(f"/api/v1/ledger/loans/{loan['id']}/", {"settled_on": today}, format="json")
        self.assertEqual(self.debts()["totals"]["TRY"], {"credit": "0.00", "debt": "500.00"})
        self.assertEqual([x["person"] for x in self.client.get("/api/v1/ledger/loans/").json()], ["Ahmet"])
        self.assertEqual(client_for(make_user("ali")).get(f"/api/v1/ledger/loans/{loan['id']}/").status_code, 404)

    def test_loans_do_not_touch_income_or_expense(self):
        body = {"direction": "lent", "person": "Ahmet", "amount": "2000.00", "date": "2026-11-20"}
        self.client.post("/api/v1/ledger/loans/", body, format="json")
        tr = self.client.get("/api/v1/ledger/overview/?month=2026-11").json()["currencies"]
        self.assertEqual(tr, [])


class SavingsInWalletTests(TestCase):
    def test_moves_and_target_show_in_overview_without_touching_net(self):
        user = make_user("berk")
        client = client_for(user)
        client.post(
            "/api/v1/savings/moves/", {"direction": "in", "amount": "10000", "date": "2026-11-05"}, format="json"
        )
        client.post(
            "/api/v1/savings/moves/", {"direction": "out", "amount": "2500", "date": "2026-11-20"}, format="json"
        )
        body = {
            "currency": "TRY",
            "items": [{"category": "_savings", "amount": "15000"}, {"category": "", "amount": "40000"}],
        }
        self.assertEqual(client.put("/api/v1/ledger/budgets/", body, format="json").status_code, 204)
        data = client.get("/api/v1/ledger/overview/?month=2026-11").json()
        self.assertEqual(data["savings"], {"moved": "7500.00", "target": "15000.00"})
        tr = data["currencies"][0]
        self.assertEqual((tr["net"], tr["budget"], tr["categories"]), ("0.00", "40000.00", []))


class CashFlowTests(DebtTests):
    """Wallet shows real money: a share someone else paid moves no cash until settled."""

    def month(self, user=None):
        data = client_for(user or self.berk).get("/api/v1/ledger/month/").json()
        return data, next(c for c in data["currencies"] if c["currency"] == "TRY")

    def test_share_paid_by_friend_moves_cash_only_when_settled(self):
        today = timezone.localdate()
        self.client.post(
            "/api/v1/ledger/transactions/",
            {"kind": "income", "amount": "200.00", "category": "salary", "date": today.isoformat()},
            format="json",
        )
        self.expense("Market", "200.00", today.replace(day=1).isoformat())
        data, tr = self.month()
        self.assertEqual((tr["cash_net"], tr["group_expense"]), ("200.00", "100.00"))
        self.assertEqual([m["type"] for m in data["movements"]], ["tx"])
        self.assertEqual(data["debts"]["totals"]["TRY"]["debt"], "100.00")

        self.pay("100.00")
        data, tr = self.month()
        self.assertEqual((tr["cash_in"], tr["cash_out"], tr["cash_net"]), ("200.00", "100.00", "100.00"))
        settle = next(m for m in data["movements"] if m["type"] == "settlement")
        self.assertEqual((settle["amount"], settle["person"]), ("-100.00", "berkay"))

        _, theirs = self.month(self.berkay)
        self.assertEqual(theirs["cash_net"], "-100.00")  # paid 200, got 100 back

    def test_loans_and_savings_move_cash(self):
        today = timezone.localdate().isoformat()
        loan = self.client.post(
            "/api/v1/ledger/loans/", {"direction": "lent", "person": "Ali", "amount": "50.00"}, format="json"
        ).json()
        self.client.patch(f"/api/v1/ledger/loans/{loan['id']}/", {"settled_on": today}, format="json")
        self.client.post("/api/v1/savings/moves/", {"direction": "in", "amount": "30.00", "date": today}, format="json")
        data, tr = self.month()
        self.assertEqual((tr["cash_in"], tr["cash_out"]), ("50.00", "80.00"))
        self.assertEqual(sorted(m["type"] for m in data["movements"]), ["loan", "loan", "saving"])

    def test_wallet_balance_starts_from_opening(self):
        today = timezone.localdate()
        self.client.post(
            "/api/v1/ledger/transactions/",
            {"kind": "expense", "amount": "40.00", "category": "food", "date": today.isoformat()},
            format="json",
        )
        w = self.client.get("/api/v1/ledger/wallet/?currency=TRY").json()
        self.assertEqual((w["balance"], w["opening"]), ("-40.00", None))
        self.assertEqual(len(w["months"]), 12)
        self.assertEqual((w["months"][-1]["out"], w["months"][-1]["spent"]), ("40.00", "40.00"))

        res = self.client.put("/api/v1/ledger/opening/", {"currency": "TRY", "amount": "1000.00"}, format="json")
        self.assertEqual(res.status_code, 204)
        w = self.client.get("/api/v1/ledger/wallet/?currency=TRY").json()
        self.assertEqual(w["balance"], "960.00")
        self.assertIsNone(w["months"][0]["balance"])


class CardTests(TestCase):
    """Card purchases are spending now, cash only when the statement is paid."""

    def setUp(self):
        self.user = make_user("berk")
        self.client = client_for(self.user)
        res = self.client.post(
            "/api/v1/ledger/cards/", {"name": "Bonus", "statement_day": 8, "due_day": 18}, format="json"
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.card = Card.objects.get()

    def test_statement_math(self):
        c = self.card
        self.assertEqual(closing_for(c, date(2026, 12, 8)), date(2026, 12, 8))
        self.assertEqual(closing_for(c, date(2026, 12, 9)), date(2027, 1, 8))
        self.assertEqual(due_for(c, date(2027, 1, 8)), date(2027, 1, 18))
        late = Card(statement_day=31, due_day=10)
        self.assertEqual(closing_for(late, date(2027, 2, 14)), date(2027, 2, 28))
        self.assertEqual(due_for(late, date(2027, 2, 28)), date(2027, 3, 10))

    def test_card_spend_counts_as_expense_but_cash_moves_on_payment(self):
        today = timezone.localdate()
        res = self.client.post(
            "/api/v1/ledger/transactions/",
            {
                "kind": "expense",
                "amount": "300.00",
                "category": "food",
                "date": today.isoformat(),
                "card": self.card.pk,
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        data = self.client.get("/api/v1/ledger/month/").json()
        tr = next(c for c in data["currencies"] if c["currency"] == "TRY")
        self.assertEqual((tr["own_expense"], tr["cash_out"], tr["balance"]), ("300.00", "0.00", "0.00"))
        row = data["movements"][0]
        self.assertEqual((row["cash"], row["card_name"]), (False, "Bonus"))
        card = data["cards"]["cards"][0]
        self.assertEqual((card["debt"], card["statements"][0]["count"]), ("300.00", 1))

        # Paid early: cash leaves today, debt is gone.
        closing = card["statements"][0]["closing"]
        if closing <= today.isoformat():
            res = self.client.put(
                f"/api/v1/ledger/cards/{self.card.pk}/paid/",
                {"closing": closing, "paid_on": today.isoformat()},
                format="json",
            )
            self.assertEqual(res.status_code, 204)
            data = self.client.get("/api/v1/ledger/month/").json()
            tr = next(c for c in data["currencies"] if c["currency"] == "TRY")
            self.assertEqual(
                (tr["cash_out"], tr["balance"], data["cards"]["totals"]["TRY"]), ("300.00", "-300.00", "0.00")
            )
            self.assertIn("card", [m["type"] for m in data["movements"]])

    def test_past_statement_is_paid_on_due_day(self):
        old = date(2026, 1, 5)
        Transaction.objects.create(
            owner=self.user, kind="expense", amount_minor=10000, category="food", date=old, card=self.card
        )
        flows = daily_flows(self.user)["TRY"]
        self.assertEqual(flows, {date(2026, 1, 18): -10000})
        res = self.client.put(
            f"/api/v1/ledger/cards/{self.card.pk}/paid/",
            {"closing": "2026-01-08", "paid_on": "2026-01-10"},
            format="json",
        )
        self.assertEqual(res.status_code, 204)
        self.assertEqual(daily_flows(self.user)["TRY"], {date(2026, 1, 10): -10000})
        bad = self.client.put(
            f"/api/v1/ledger/cards/{self.card.pk}/paid/",
            {"closing": "2026-01-08", "paid_on": "2026-01-07"},
            format="json",
        )
        self.assertEqual(bad.status_code, 400)

    def test_card_rules(self):
        body = {"kind": "income", "amount": "5.00", "category": "salary", "date": "2026-11-01", "card": self.card.pk}
        self.assertEqual(self.client.post("/api/v1/ledger/transactions/", body, format="json").status_code, 400)
        body.update(kind="expense", category="food", currency="EUR")
        self.assertEqual(self.client.post("/api/v1/ledger/transactions/", body, format="json").status_code, 400)
        other = client_for(make_user("ali"))
        body.update(currency="TRY")
        self.assertEqual(other.post("/api/v1/ledger/transactions/", body, format="json").status_code, 400)
        self.assertEqual(other.get(f"/api/v1/ledger/cards/{self.card.pk}/").status_code, 404)

    def test_installments_on_card_each_join_their_statement(self):
        res = self.client.post(
            "/api/v1/ledger/plans/",
            {"kind": "expense", "category": "tech", "amount": "300.00", "count": 3,
             "start_date": "2026-01-20", "card": self.card.pk},
            format="json",
        )  # fmt: skip
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Transaction.objects.filter(card=self.card).count(), 3)
        days = sorted(daily_flows(self.user, until=date(2026, 5, 1))["TRY"])
        self.assertEqual(days, [date(2026, 2, 18), date(2026, 3, 18), date(2026, 4, 18)])

    def test_card_detail_lists_statements_with_purchases(self):
        for day, amount in ((date(2026, 1, 5), 10000), (date(2026, 1, 9), 2500), (date(2026, 1, 20), 500)):
            Transaction.objects.create(
                owner=self.user, kind="expense", amount_minor=amount, category="food", date=day, card=self.card
            )
        data = self.client.get(f"/api/v1/ledger/cards/{self.card.pk}/detail/").json()
        self.assertEqual([s["closing"] for s in data["statements"]], ["2026-02-08", "2026-01-08"])
        self.assertEqual([s["amount"] for s in data["statements"]], ["30.00", "100.00"])
        self.assertEqual(len(data["statements"][0]["items"]), 2)
        self.assertTrue(all(s["paid"] for s in data["statements"]))
        other = client_for(make_user("ali"))
        self.assertEqual(other.get(f"/api/v1/ledger/cards/{self.card.pk}/detail/").status_code, 404)
