from decimal import Decimal

from django.core.cache import cache
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.extra.django import TestCase

from apps.core.testing import make_nest, make_user

from . import balances, services
from .allocation import simplify_debts
from .models import ExpensePayer, ExpenseShare

N = 4
cents = st.integers(min_value=1, max_value=5_000_000)
people = st.lists(st.integers(0, N - 1), min_size=1, max_size=N, unique=True)


@st.composite
def expenses(draw):
    method = draw(st.sampled_from(["equal", "exact", "percent", "shares", "itemized"]))
    total = draw(cents)
    who = draw(people)
    if method == "equal":
        split = {"method": method, "participants": who}
    elif method == "itemized":
        items = draw(st.lists(st.tuples(cents, people), min_size=1, max_size=5))
        total = sum(a for a, _ in items)
        split = {
            "method": method,
            "items": [{"name": "x", "amount": Decimal(a) / 100, "participants": p} for a, p in items],
        }
    elif method == "exact":
        cuts = sorted(draw(st.lists(st.integers(0, total), min_size=len(who) - 1, max_size=len(who) - 1)))
        parts = [b - a for a, b in zip([0, *cuts], [*cuts, total], strict=True)]
        split = {
            "method": method,
            "entries": [{"user": u, "value": Decimal(p) / 100} for u, p in zip(who, parts, strict=True)],
        }
    elif method == "percent":
        cuts = sorted(draw(st.lists(st.integers(0, 100), min_size=len(who) - 1, max_size=len(who) - 1)))
        parts = [b - a for a, b in zip([0, *cuts], [*cuts, 100], strict=True)]
        split = {
            "method": method,
            "entries": [{"user": u, "value": Decimal(p)} for u, p in zip(who, parts, strict=True)],
        }
    else:
        split = {"method": method, "entries": [{"user": u, "value": Decimal(draw(st.integers(1, 9)))} for u in who]}
    payer = draw(st.integers(0, N - 1))
    return {"amount": Decimal(total) / 100, "payer": payer, "split": split}


class BalanceInvariants(TestCase):
    @settings(max_examples=60, deadline=None)
    @given(st.lists(expenses(), min_size=1, max_size=8))
    def test_any_history_nets_to_zero_and_settles(self, drawn):
        cache.clear()
        users = [make_user(f"u{i}") for i in range(N)]
        nest = make_nest(users[0], *users[1:])
        ids = [u.pk for u in users]

        def remap(split):
            split = {**split}
            if "participants" in split:
                split["participants"] = [ids[i] for i in split["participants"]]
            if "entries" in split:
                split["entries"] = [{**e, "user": ids[e["user"]]} for e in split["entries"]]
            if "items" in split:
                split["items"] = [{**i, "participants": [ids[p] for p in i["participants"]]} for i in split["items"]]
            return split

        for e in drawn:
            data = {
                "title": "t",
                "category": "other",
                "note": "",
                "amount": e["amount"],
                "payers": [{"user": ids[e["payer"]]}],
                "split": remap(e["split"]),
            }
            expense = services.create_expense(nest, users[0], data)
            paid = sum(ExpensePayer.objects.filter(expense=expense).values_list("amount_minor", flat=True))
            owed = sum(ExpenseShare.objects.filter(expense=expense).values_list("amount_minor", flat=True))
            self.assertEqual(paid, expense.amount_minor)
            self.assertEqual(owed, expense.amount_minor)

        net = balances.get_net(nest.pk)
        self.assertEqual(sum(net.values()), 0)
        for debtor, creditor, amount in simplify_debts(net):
            net[debtor] += amount
            net[creditor] -= amount
        self.assertTrue(all(v == 0 for v in net.values()))
