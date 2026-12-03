from collections import defaultdict

from apps.expenses.balances import user_nets
from apps.expenses.models import Expense, ExpensePayer, ExpenseShare
from apps.expenses.money import from_minor, to_minor
from apps.nests.models import Nest

from .models import Loan


def _group_items(user, nest_id=None):
    """Open group items, oldest settled first (payments clear the oldest debts)."""
    nests = Nest.objects.filter(memberships__user=user)
    if nest_id is not None:
        nests = nests.filter(pk=nest_id)
    nests = {n.pk: n for n in nests}
    nets = user_nets(user, list(nests))

    delta = defaultdict(int)  # expense -> paid minus share
    for eid, amount in ExpensePayer.objects.filter(user=user, expense__nest_id__in=nests).values_list(
        "expense_id", "amount_minor"
    ):
        delta[eid] += amount
    for eid, amount in ExpenseShare.objects.filter(user=user, expense__nest_id__in=nests).values_list(
        "expense_id", "amount_minor"
    ):
        delta[eid] -= amount

    open_ids = [eid for eid, d in delta.items() if d]
    expenses = {}
    if open_ids:
        qs = Expense.objects.filter(pk__in=open_ids).prefetch_related("payers__user", "shares__user")
        expenses = {e.pk: e for e in qs}

    by_nest = defaultdict(list)
    for eid in open_ids:
        e = expenses[eid]
        by_nest[e.nest_id].append(e)

    items = []
    for nid, nest in nests.items():
        net = nets.get(nid, 0)
        if not net:
            continue
        kind = "debt" if net < 0 else "credit"
        left = abs(net)
        rows = [e for e in by_nest[nid] if (delta[e.pk] < 0) == (kind == "debt")]
        rows.sort(key=lambda e: (e.date, e.pk), reverse=True)  # newest stay open
        for e in rows:
            if left <= 0:
                break
            full = abs(delta[e.pk])
            amount = min(full, left)
            left -= amount
            if kind == "debt":
                people = [p.user.label for p in e.payers.all() if p.user_id != user.pk]
            else:
                people = [s.user.label for s in e.shares.all() if s.user_id != user.pk and s.amount_minor]
            items.append(_group_row(kind, nest, e.pk, e.title, e.date, amount, full, people))
        if left > 0:  # payments that don't match any expense
            items.append(_group_row(kind, nest, None, "Önceki hesap", None, left, left, []))
    return items


def _group_row(kind, nest, expense_id, title, date, amount, full, people):
    return {
        "kind": kind,
        "source": "group",
        "nest_id": nest.pk,
        "nest_name": nest.name,
        "expense_id": expense_id,
        "title": title,
        "date": date.isoformat() if date else None,
        "currency": nest.currency,
        "amount": from_minor(amount),
        "full": from_minor(full),
        "people": people,
    }


def open_debts(user, nest_id=None):
    items = _group_items(user, nest_id)
    if nest_id is None:
        for loan in Loan.objects.filter(owner=user, settled_on__isnull=True).order_by("-date", "-pk"):
            items.append(
                {
                    "kind": "credit" if loan.direction == Loan.Direction.LENT else "debt",
                    "source": "personal",
                    "loan_id": loan.pk,
                    "title": loan.person,
                    "note": loan.note,
                    "date": loan.date.isoformat(),
                    "currency": loan.currency,
                    "amount": from_minor(loan.amount_minor),
                    "full": from_minor(loan.amount_minor),
                    "people": [loan.person],
                }
            )
    totals = defaultdict(lambda: {"credit": 0, "debt": 0})
    for row in items:
        totals[row["currency"]][row["kind"]] += to_minor(row["amount"])
    return {
        "items": items,
        "totals": {c: {k: from_minor(v) for k, v in t.items()} for c, t in totals.items()},
    }
