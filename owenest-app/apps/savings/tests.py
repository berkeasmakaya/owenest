from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.utils import timezone

from apps.core.testing import client_for, make_user

from .models import Asset, CashMove, Price
from .portfolio import summary
from .prices import _num, fetch_truncgil, refresh_all

API = "/api/v1/savings"


class SavingsTests(TestCase):
    def setUp(self):
        self.user = make_user("berk")
        self.client = client_for(self.user)

    def deposit(self, amount, direction="in"):
        return self.client.post(f"{API}/moves/", {"direction": direction, "amount": amount}, format="json")

    def trade(self, **data):
        body = {"kind": "stock", "code": "thyao", "side": "buy", "quantity": "20", "price": "25", "date": "2026-10-01"}
        return self.client.post(f"{API}/trades/", {**body, **data}, format="json")

    def summary(self):
        return self.client.get(f"{API}/summary/").json()

    def test_average_cost_and_realized_profit(self):
        self.deposit("10000.00")
        self.assertEqual(self.trade().status_code, 201)
        res = self.trade(code="THYAO.IS", quantity="30", price="30", date="2026-11-01")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(Asset.objects.count(), 1)  # same stock, one asset
        row = self.summary()["assets"][0]
        self.assertEqual((row["quantity"], row["avg_price"], row["cost"]), ("50", "28.0000", "1400.00"))

        res = self.trade(side="sell", quantity="20", price="35", date="2026-11-15")
        self.assertEqual(res.status_code, 201, res.content)
        data = self.summary()
        row = data["assets"][0]
        self.assertEqual((row["quantity"], row["avg_price"], row["realized"]), ("30", "28.0000", "140.00"))
        self.assertEqual(data["cash"], "9300.00")  # 10000 - 1400 + 700
        self.assertEqual(data["realized"], "140.00")

    def test_fees_go_into_cost_and_out_of_proceeds(self):
        self.deposit("1000.00")
        self.trade(quantity="10", price="10", fee="5.00")
        self.trade(side="sell", quantity="10", price="12", fee="5.00", date="2026-10-02")
        data = self.summary()
        self.assertEqual(data["realized"], "10.00")  # 120 - 5 - 105
        self.assertEqual(data["cash"], "1010.00")

    def test_cannot_sell_more_than_held(self):
        self.deposit("1000.00")
        self.trade(quantity="5", price="10")
        res = self.trade(side="sell", quantity="6", price="10", date="2026-10-02")
        self.assertEqual(res.status_code, 400)
        self.assertIn("quantity", res.json()["error"]["fields"])
        # Selling before the buy date is overselling too.
        self.assertEqual(self.trade(side="sell", quantity="1", price="10", date="2026-09-01").status_code, 400)

    def test_buy_needs_cash_or_wallet_funding(self):
        self.deposit("100.00")
        res = self.trade(quantity="10", price="25")
        self.assertEqual(res.status_code, 400)
        self.assertIn("cash", res.json()["error"]["fields"])
        self.assertEqual(self.trade(quantity="10", price="25", fund_from_wallet=True).status_code, 201)
        self.assertEqual(self.summary()["cash"], "0.00")
        self.assertEqual(sorted(CashMove.objects.values_list("amount_minor", flat=True)), [10000, 15000])

    def test_cash_can_not_go_negative(self):
        self.deposit("500.00")
        self.assertEqual(self.deposit("600.00", direction="out").status_code, 400)
        self.trade(quantity="10", price="40")
        move = CashMove.objects.get()
        self.assertEqual(self.client.delete(f"{API}/moves/{move.pk}/").status_code, 400)
        self.assertTrue(CashMove.objects.exists())

    def test_catalog_assets_and_prices(self):
        self.deposit("100000.00")
        res = self.trade(kind="gold", code="ceyrek", quantity="2", price="10000")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(self.trade(kind="gold", code="kulce", quantity="1", price="1").status_code, 400)
        Price.objects.create(kind="gold", code="ceyrek", price=Decimal("10500"), source="t", fetched_at=timezone.now())
        row = self.summary()["assets"][0]
        self.assertEqual((row["name"], row["value"], row["unrealized"]), ("Çeyrek altın", "21000.00", "1000.00"))

    def test_manual_price_for_funds(self):
        self.deposit("1000.00")
        self.trade(kind="fund", code="tte", name="İş Teknoloji Fonu", quantity="100", price="5")
        asset = Asset.objects.get()
        self.assertEqual((asset.code, asset.name), ("TTE", "İş Teknoloji Fonu"))
        row = self.summary()["assets"][0]
        self.assertIsNone(row["price"])
        self.assertEqual(row["value"], "500.00")  # shown at cost until priced
        self.client.patch(f"{API}/assets/{asset.pk}/", {"manual_price": "6"}, format="json")
        row = self.summary()["assets"][0]
        self.assertEqual((row["price_source"], row["value"], row["unrealized"]), ("manual", "600.00", "100.00"))

    def test_goal_progress_uses_total_savings(self):
        self.deposit("5000.00")
        deadline = (timezone.localdate() + timedelta(days=150)).isoformat()
        self.client.post(f"{API}/goals/", {"title": "Tatil", "target": "20000", "deadline": deadline}, format="json")
        goal = self.summary()["goals"][0]
        self.assertEqual((goal["progress"], goal["left"]), (0.25, "15000.00"))
        self.assertIsNotNone(goal["monthly_needed"])

    def test_future_dates_rejected(self):
        later = (timezone.localdate() + timedelta(days=2)).isoformat()
        self.assertEqual(
            self.client.post(
                f"{API}/moves/", {"direction": "in", "amount": "1", "date": later}, format="json"
            ).status_code,
            400,
        )

    def test_private(self):
        self.deposit("1000.00")
        self.trade()
        other = client_for(make_user("ali"))
        self.assertEqual(other.get(f"{API}/summary/").json()["assets"], [])
        asset = Asset.objects.get()
        self.assertEqual(other.delete(f"{API}/assets/{asset.pk}/").status_code, 404)
        res = other.post(
            f"{API}/trades/", {"asset": asset.pk, "side": "sell", "quantity": "1", "price": "1"}, format="json"
        )
        self.assertEqual(res.status_code, 400)

    def test_summary_without_anything(self):
        data = summary(self.user, date(2026, 12, 3))
        self.assertEqual((data["total"], data["assets"], data["goals"]), ("0.00", [], []))


class PriceTests(TestCase):
    def test_number_parsing(self):
        self.assertEqual(_num("6.155,20"), Decimal("6155.20"))
        self.assertEqual(_num("%2,81"), Decimal("2.81"))
        self.assertEqual(_num(50.88), Decimal("50.88"))

    def test_truncgil_uses_buying_price(self):
        payload = {
            "gram-altin": {"Buying": "6.154,13", "Selling": "6.155,20", "Change": "%2,81"},
            "USD": {"Buying": 50.88},
        }
        with mock.patch("apps.savings.prices.requests.get") as get:
            get.return_value.json.return_value = payload
            found = fetch_truncgil()
        self.assertEqual(found[("gold", "gram")], (Decimal("6154.13"), Decimal("2.81")))
        self.assertEqual(found[("fx", "USD")][0], Decimal("50.88"))

    def test_provider_failure_keeps_old_prices(self):
        Price.objects.create(kind="fx", code="USD", price=Decimal("50"), source="t", fetched_at=timezone.now())
        with mock.patch("apps.savings.prices.requests.get", side_effect=OSError("down")):
            refresh_all()
        self.assertEqual(Price.objects.get().price, Decimal("50"))
