from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from apps.activity.models import Activity
from apps.core.testing import VALID_IBAN, client_for, make_nest, make_user


class ExpenseApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.berk = make_user("berk", iban=VALID_IBAN)
        self.ali = make_user("ali")
        self.can = make_user("can")
        self.nest = make_nest(self.berk, self.ali, self.can)
        self.base = f"/api/v1/nests/{self.nest.id}"

    def post(self, user, split, amount="300.00", payers=None, **extra):
        payload = {
            "title": "Market",
            "amount": amount,
            "payers": payers or [{"user": user.id}],
            "split": split,
            **extra,
        }
        return client_for(user).post(f"{self.base}/expenses/", payload, format="json")

    def balances(self, user=None):
        return client_for(user or self.berk).get(f"{self.base}/balances/").json()

    def nets(self):
        return {row["user"]["id"]: row["net"] for row in self.balances()["members"]}

    def everyone(self):
        return [self.berk.id, self.ali.id, self.can.id]

    # --- split methods ---

    def test_equal(self):
        res = self.post(self.berk, {"method": "equal", "participants": self.everyone()}, amount="100.00")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(sorted(s["amount"] for s in res.json()["shares"]), ["33.33", "33.33", "33.34"])
        self.assertEqual(self.nets(), {self.berk.id: "66.66", self.ali.id: "-33.33", self.can.id: "-33.33"})

    def test_exact(self):
        entries = [{"user": self.ali.id, "value": "200.00"}, {"user": self.can.id, "value": "100.00"}]
        res = self.post(self.berk, {"method": "exact", "entries": entries})
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(self.nets()[self.ali.id], "-200.00")

    def test_percent(self):
        entries = [
            {"user": self.berk.id, "value": "50"},
            {"user": self.ali.id, "value": "25"},
            {"user": self.can.id, "value": "25"},
        ]
        res = self.post(self.berk, {"method": "percent", "entries": entries}, amount="1000.00")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(self.nets(), {self.berk.id: "500.00", self.ali.id: "-250.00", self.can.id: "-250.00"})

    def test_shares(self):
        entries = [{"user": self.ali.id, "value": "2"}, {"user": self.can.id, "value": "1"}]
        self.post(self.berk, {"method": "shares", "entries": entries}, amount="900.00")
        self.assertEqual(self.nets()[self.ali.id], "-600.00")
        self.assertEqual(self.nets()[self.can.id], "-300.00")

    def test_itemized_receipt(self):
        items = [
            {"name": "Süt", "amount": "40.00", "participants": [self.berk.id, self.ali.id]},
            {"name": "Şarap", "amount": "300.00", "participants": [self.can.id]},
            {"name": "Ekmek", "amount": "15.00", "participants": self.everyone()},
        ]
        res = client_for(self.berk).post(
            f"{self.base}/expenses/",
            {
                "title": "Market fişi",
                "payers": [{"user": self.berk.id}],
                "split": {"method": "itemized", "items": items},
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        body = res.json()
        self.assertEqual(body["amount"], "355.00")
        self.assertEqual([i["name"] for i in body["items"]], ["Süt", "Şarap", "Ekmek"])
        self.assertEqual(self.nets(), {self.berk.id: "330.00", self.ali.id: "-25.00", self.can.id: "-305.00"})

    def test_itemized_amount_must_match_items(self):
        items = [{"name": "Süt", "amount": "40.00", "participants": [self.ali.id]}]
        res = self.post(self.berk, {"method": "itemized", "items": items}, amount="50.00")
        self.assertEqual(res.status_code, 400)

    def test_multiple_payers(self):
        payers = [{"user": self.berk.id, "amount": "200.00"}, {"user": self.ali.id, "amount": "100.00"}]
        res = self.post(self.berk, {"method": "equal", "participants": self.everyone()}, payers=payers)
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(self.nets(), {self.berk.id: "100.00", self.ali.id: "0.00", self.can.id: "-100.00"})

    # --- validation ---

    def test_rejects_bad_input(self):
        cases = {
            "payers dont add up": dict(
                payers=[{"user": self.berk.id, "amount": "10.00"}, {"user": self.ali.id, "amount": "10.00"}]
            ),
            "zero amount": dict(amount="0"),
            "sub-cent amount": dict(amount="10.005"),
            "duplicate participant": dict(split={"method": "equal", "participants": [self.ali.id, self.ali.id]}),
            "percent over 100": dict(split={"method": "percent", "entries": [{"user": self.ali.id, "value": "120"}]}),
            "missing entries": dict(split={"method": "shares"}),
        }
        outsider = make_user("eve")
        cases["outsider participant"] = dict(split={"method": "equal", "participants": [outsider.id]})
        cases["outsider payer"] = dict(payers=[{"user": outsider.id}])
        for name, overrides in cases.items():
            split = overrides.pop("split", {"method": "equal", "participants": self.everyone()})
            res = self.post(self.berk, split, **overrides)
            self.assertEqual(res.status_code, 400, name)
            self.assertEqual(res.json()["error"]["code"], "validation_error", name)

    # --- editing ---

    def test_edit_requires_current_version(self):
        expense = self.post(self.ali, {"method": "equal", "participants": self.everyone()}).json()
        url = f"{self.base}/expenses/{expense['id']}/"
        body = {
            "title": "Market",
            "amount": "600.00",
            "payers": [{"user": self.ali.id}],
            "split": {"method": "equal", "participants": self.everyone()},
        }
        self.assertEqual(client_for(self.ali).put(url, {**body, "version": 1}, format="json").status_code, 200)
        stale = client_for(self.ali).put(url, {**body, "version": 1}, format="json")
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(self.nets()[self.ali.id], "400.00")

    def test_only_creator_or_owner_edits(self):
        expense = self.post(self.ali, {"method": "equal", "participants": self.everyone()}).json()
        url = f"{self.base}/expenses/{expense['id']}/"
        self.assertFalse(client_for(self.can).get(url).json()["can_edit"])
        self.assertEqual(client_for(self.can).delete(url).status_code, 403)
        self.assertTrue(client_for(self.berk).get(url).json()["can_edit"])
        self.assertEqual(client_for(self.berk).delete(url).status_code, 204)
        self.assertEqual(self.nets()[self.ali.id], "0.00")

    def test_changes_are_logged(self):
        expense = self.post(self.ali, {"method": "equal", "participants": self.everyone()}).json()
        client_for(self.ali).delete(f"{self.base}/expenses/{expense['id']}/")
        verbs = list(Activity.objects.filter(nest=self.nest).order_by("id").values_list("verb", flat=True))
        self.assertEqual(verbs, ["expense.created", "expense.deleted"])
        feed = client_for(self.can).get(f"{self.base}/activity/").json()["results"]
        self.assertEqual(feed[0]["verb"], "expense.deleted")

    # --- idempotency ---

    def test_double_submit_creates_one_expense(self):
        client = client_for(self.berk)
        payload = {
            "title": "Kira",
            "amount": "100.00",
            "payers": [{"user": self.berk.id}],
            "split": {"method": "equal", "participants": self.everyone()},
        }
        first = client.post(f"{self.base}/expenses/", payload, format="json", HTTP_IDEMPOTENCY_KEY="abc")
        second = client.post(f"{self.base}/expenses/", payload, format="json", HTTP_IDEMPOTENCY_KEY="abc")
        self.assertEqual(first.json()["id"], second.json()["id"])
        self.assertEqual(second["Idempotent-Replayed"], "true")
        self.assertEqual(len(client.get(f"{self.base}/expenses/").json()["results"]), 1)

    # --- settlements ---

    def test_settle_up_flow(self):
        self.post(self.berk, {"method": "equal", "participants": self.everyone()})
        transfers = self.balances()["transfers"]
        self.assertEqual(len(transfers), 2)
        self.assertTrue(all(t["to"]["iban"] == VALID_IBAN for t in transfers))

        pay = lambda amount: client_for(self.ali).post(  # noqa: E731
            f"{self.base}/settlements/",
            {"from_user": self.ali.id, "to_user": self.berk.id, "amount": amount},
            format="json",
        )
        self.assertEqual(pay("150.00").status_code, 400)
        self.assertEqual(pay("40.00").status_code, 201)
        self.assertEqual(self.nets()[self.ali.id], "-60.00")
        self.assertEqual(pay("60.00").status_code, 201)
        self.assertEqual(self.nets()[self.ali.id], "0.00")

    def test_third_party_cannot_record_settlement(self):
        self.post(self.berk, {"method": "equal", "participants": self.everyone()})
        res = client_for(self.can).post(
            f"{self.base}/settlements/",
            {"from_user": self.ali.id, "to_user": self.berk.id, "amount": "10.00"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    # --- membership rules ---

    def test_cannot_leave_with_open_balance(self):
        self.post(self.berk, {"method": "equal", "participants": self.everyone()})
        self.assertEqual(client_for(self.ali).post(f"{self.base}/leave/").status_code, 400)
        client_for(self.ali).post(
            f"{self.base}/settlements/",
            {"from_user": self.ali.id, "to_user": self.berk.id, "amount": "100.00"},
            format="json",
        )
        self.assertEqual(client_for(self.ali).post(f"{self.base}/leave/").status_code, 204)
        ids = [r["user"]["id"] for r in self.balances()["members"]]
        self.assertNotIn(self.ali.id, ids)

    def test_owner_cannot_delete_nest_with_open_debts(self):
        self.post(self.berk, {"method": "equal", "participants": self.everyone()})
        self.assertEqual(client_for(self.berk).delete(f"{self.base}/").status_code, 400)

    def test_transfer_ownership(self):
        client = client_for(self.berk)
        self.assertEqual(
            client.post(f"{self.base}/transfer_ownership/", {"user": self.ali.id}, format="json").status_code, 204
        )
        self.assertEqual(client_for(self.ali).get(f"{self.base}/").json()["owner_id"], self.ali.id)
        self.assertEqual(client.post(f"{self.base}/rotate_invite/").status_code, 403)

    def test_home_shows_my_net_per_nest(self):
        self.post(self.berk, {"method": "equal", "participants": self.everyone()})
        nests = client_for(self.ali).get("/api/v1/nests/").json()
        self.assertEqual(nests[0]["my_net"], "-100.00")

    # --- performance ---

    def test_expense_list_query_count_is_constant(self):
        for _ in range(3):
            self.post(self.berk, {"method": "equal", "participants": self.everyone()})
        client = client_for(self.berk)
        with CaptureQueriesContext(connection) as small:
            client.get(f"{self.base}/expenses/")
        for _ in range(10):
            self.post(self.berk, {"method": "equal", "participants": self.everyone()})
        with CaptureQueriesContext(connection) as large:
            client.get(f"{self.base}/expenses/")
        self.assertEqual(len(small), len(large))


class FutureDateTests(TestCase):
    def test_future_expense_and_settlement_are_rejected(self):
        from datetime import timedelta

        from django.utils import timezone

        ali, berk = make_user("ali"), make_user("berk")
        nest = make_nest(ali, berk)
        client = client_for(ali)
        later = (timezone.localdate() + timedelta(days=3)).isoformat()
        body = {
            "title": "Kira",
            "amount": "100.00",
            "date": later,
            "payers": [{"user": ali.id}],
            "split": {"method": "equal", "participants": [ali.id, berk.id]},
        }
        self.assertEqual(client.post(f"/api/v1/nests/{nest.id}/expenses/", body, format="json").status_code, 400)
        pay = {"from_user": berk.id, "to_user": ali.id, "amount": "50.00", "date": later}
        self.assertEqual(client.post(f"/api/v1/nests/{nest.id}/settlements/", pay, format="json").status_code, 400)
