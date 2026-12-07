"""Wallet cash flow: money that actually entered or left the user's pocket.

Group shares are spending, not cash: they only move cash when paid
(as the payer of an expense or through a settlement).
"""

import calendar
from collections import defaultdict
from datetime import date

from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth

from apps.expenses.models import ExpensePayer, ExpenseShare, Settlement
from apps.expenses.money import from_minor
from apps.savings.models import CashMove

from .cards import closing_for, due_for, user_statements
from .models import Loan, OpeningBalance, Transaction


def _between(field, since, until):
    q = Q()
    if since:
        q &= Q(**{f"{field}__gte": since})
    if until:
        q &= Q(**{f"{field}__lte": until})
    return q


def daily_flows(user, since=None, until=None):
    """{currency: {date: signed minor}} for every cash source."""
    out = defaultdict(lambda: defaultdict(int))

    def add(rows, sign=1):
        for currency, day, total in rows:
            out[currency][day] += sign * total

    tx = Transaction.objects.filter(Q(owner=user, card__isnull=True) & _between("date", since, until))
    for kind, sign in ((Transaction.Kind.INCOME, 1), (Transaction.Kind.EXPENSE, -1)):
        add(tx.filter(kind=kind).values_list("currency", "date").annotate(t=Sum("amount_minor")).order_by(), sign)

    paid = ExpensePayer.objects.filter(Q(user=user) & _between("expense__date", since, until))
    add(paid.values_list("expense__nest__currency", "expense__date").annotate(t=Sum("amount_minor")).order_by(), -1)

    st = Settlement.objects.filter(_between("date", since, until))
    add(st.filter(from_user=user).values_list("nest__currency", "date").annotate(t=Sum("amount_minor")).order_by(), -1)
    add(st.filter(to_user=user).values_list("nest__currency", "date").annotate(t=Sum("amount_minor")).order_by(), 1)

    loans = Loan.objects.filter(owner=user)
    for direction, sign in ((Loan.Direction.LENT, -1), (Loan.Direction.BORROWED, 1)):
        mine = loans.filter(direction=direction)
        add(
            mine.filter(_between("date", since, until))
            .values_list("currency", "date")
            .annotate(t=Sum("amount_minor"))
            .order_by(),
            sign,
        )
        add(
            mine.filter(Q(settled_on__isnull=False) & _between("settled_on", since, until))
            .values_list("currency", "settled_on")
            .annotate(t=Sum("amount_minor"))
            .order_by(),
            -sign,
        )

    moves = CashMove.objects.filter(Q(owner=user) & _between("date", since, until))
    for direction, sign in ((CashMove.Direction.IN, -1), (CashMove.Direction.OUT, 1)):
        rows = moves.filter(direction=direction).values_list("date").annotate(t=Sum("amount_minor")).order_by()
        add((("TRY", day, total) for day, total in rows), sign)

    # Card purchases leave the pocket when their statement is paid.
    for rows in user_statements(user).values():
        for st in rows:
            day = st["paid_on"]
            if (since is None or day >= since) and (until is None or day <= until):
                out[st["card"].currency][day] -= st["amount"]
    return out


def month_bounds(year, month):
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def month_movements(user, year, month, today):
    """Every movement of one month, newest first; card purchases don't count as cash."""
    start, end = month_bounds(year, month)
    rows = []

    for t in Transaction.objects.filter(owner=user, date__range=(start, end)).select_related("plan", "card"):
        sign = 1 if t.kind == Transaction.Kind.INCOME else -1
        row = {"type": "tx", "key": f"t{t.pk}", "id": t.pk, "date": t.date, "currency": t.currency,
               "amount": sign * t.amount_minor, "tx": t}  # fmt: skip
        if t.card:
            c = t.card
            row.update(cash=False, card_name=c.name, card_due=due_for(c, closing_for(c, t.date)))
        rows.append(row)

    for card_rows in user_statements(user).values():
        for st in card_rows:
            if start <= st["paid_on"] <= min(end, today):
                c = st["card"]
                rows.append({
                    "type": "card", "key": f"c{c.pk}-{st['closing']}", "card_id": c.pk, "card_name": c.name,
                    "closing": st["closing"], "due": st["due"], "custom": st["custom"], "count": st["count"],
                    "date": st["paid_on"], "currency": c.currency, "amount": -st["amount"],
                })  # fmt: skip

    payers = (
        ExpensePayer.objects.filter(user=user, expense__date__range=(start, end))
        .select_related("expense__nest")
        .prefetch_related("expense__shares")
    )
    for p in payers:
        e = p.expense
        share = sum(s.amount_minor for s in e.shares.all() if s.user_id == user.pk)
        rows.append({
            "type": "group", "key": f"g{e.pk}", "expense_id": e.pk, "nest_id": e.nest_id, "nest_name": e.nest.name,
            "title": e.title, "category": e.category, "note": e.note, "date": e.date, "currency": e.nest.currency,
            "amount": -p.amount_minor, "share": from_minor(share), "total": from_minor(e.amount_minor),
        })  # fmt: skip

    settlements = Settlement.objects.filter(
        Q(from_user=user) | Q(to_user=user), date__range=(start, end)
    ).select_related("nest", "from_user", "to_user")
    for s in settlements:
        out = s.from_user_id == user.pk
        rows.append({
            "type": "settlement", "key": f"s{s.pk}", "id": s.pk, "nest_id": s.nest_id, "nest_name": s.nest.name,
            "person": (s.to_user if out else s.from_user).label, "note": s.note, "date": s.date,
            "currency": s.nest.currency, "amount": -s.amount_minor if out else s.amount_minor,
        })  # fmt: skip

    loans = Loan.objects.filter(Q(owner=user) & (Q(date__range=(start, end)) | Q(settled_on__range=(start, end))))
    for loan in loans:
        sign = -1 if loan.direction == Loan.Direction.LENT else 1
        base = {
            "type": "loan", "loan_id": loan.pk, "direction": loan.direction, "person": loan.person, "note": loan.note,
            "currency": loan.currency, "loan_date": loan.date, "settled_on": loan.settled_on,
        }  # fmt: skip
        if start <= loan.date <= end:
            rows.append({**base, "key": f"l{loan.pk}", "event": "open", "date": loan.date,
                         "amount": sign * loan.amount_minor})  # fmt: skip
        if loan.settled_on and start <= loan.settled_on <= end:
            rows.append({**base, "key": f"L{loan.pk}", "event": "settle", "date": loan.settled_on,
                         "amount": -sign * loan.amount_minor})  # fmt: skip

    for m in CashMove.objects.filter(owner=user, date__range=(start, end)):
        sign = -1 if m.direction == CashMove.Direction.IN else 1
        rows.append({"type": "saving", "key": f"v{m.pk}", "id": m.pk, "direction": m.direction, "note": m.note,
                     "date": m.date, "currency": "TRY", "amount": sign * m.amount_minor})  # fmt: skip

    rows.sort(key=lambda r: (r["date"], r["key"]), reverse=True)
    totals = defaultdict(lambda: {"in": 0, "out": 0})
    for r in rows:
        if r.get("cash", True):
            totals[r["currency"]]["in" if r["amount"] > 0 else "out"] += abs(r["amount"])
    return rows, totals


def balances_on(user, day):
    """{currency: minor} wallet balance at the end of `day`, plus openings."""
    openings = {o.currency: o for o in OpeningBalance.objects.filter(owner=user)}
    flows = daily_flows(user, until=day)
    out = {}
    for currency in set(flows) | set(openings):
        o = openings.get(currency)
        start = o.date if o else None
        moved = sum(a for d, a in flows.get(currency, {}).items() if start is None or d >= start)
        out[currency] = (o.amount_minor if o else 0) + moved
    return out, openings


def _month_key(day):
    return f"{day.year:04d}-{day.month:02d}"


def wallet_summary(user, currency, today, months=12):
    """All-time balance plus the last `months` months of cash flow."""
    opening = OpeningBalance.objects.filter(owner=user, currency=currency).first()
    flows = daily_flows(user, until=today).get(currency, {})

    first = date(today.year, today.month, 1)
    keys = []
    y, m = first.year, first.month
    for _ in range(months):
        keys.append(f"{y:04d}-{m:02d}")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    keys.reverse()

    per_month = defaultdict(lambda: {"in": 0, "out": 0})
    for day, amount in flows.items():
        bucket = per_month[_month_key(day)]
        bucket["in" if amount > 0 else "out"] += abs(amount)

    start = opening.date if opening else None
    base = opening.amount_minor if opening else 0
    counted = {d: a for d, a in flows.items() if start is None or d >= start}
    balance = base + sum(counted.values())

    series = []
    for key in keys:
        y, m = int(key[:4]), int(key[5:])
        _, end = month_bounds(y, m)
        if start and end < start:
            end_balance = None
        else:
            end_balance = base + sum(a for d, a in counted.items() if d <= end)
        flow = per_month.get(key, {"in": 0, "out": 0})
        series.append({
            "month": key, "in": from_minor(flow["in"]), "out": from_minor(flow["out"]),
            "net": from_minor(flow["in"] - flow["out"]),
            "balance": from_minor(end_balance) if end_balance is not None else None,
        })  # fmt: skip
    spent, cats = _spending(user, currency, date(*map(int, keys[0].split("-")), 1), today)
    for row in series:
        row["income"] = from_minor(spent[row["month"]]["income"])
        row["spent"] = from_minor(spent[row["month"]]["spent"])
    return {
        "currency": currency,
        "categories": [
            {
                "category": k,
                "own": from_minor(v["own"]),
                "group": from_minor(v["group"]),
                "total": from_minor(v["own"] + v["group"]),
                "budget": None,
            }
            for k, v in sorted(cats.items(), key=lambda kv: -(kv[1]["own"] + kv[1]["group"]))
        ],
        "opening": {"amount": from_minor(opening.amount_minor), "date": opening.date.isoformat()} if opening else None,
        "balance": from_minor(balance),
        "months": series,
    }


def _spending(user, currency, since, until):
    """Income and spending (own + group shares) per month, categories in total."""
    per = defaultdict(lambda: {"income": 0, "spent": 0})
    cats = defaultdict(lambda: {"own": 0, "group": 0})
    tx = Transaction.objects.filter(owner=user, currency=currency, date__range=(since, until))
    for kind, category, month, total in (
        tx.annotate(m=TruncMonth("date"))
        .values_list("kind", "category", "m")
        .annotate(t=Sum("amount_minor"))
        .order_by()
    ):
        if kind == Transaction.Kind.INCOME:
            per[_month_key(month)]["income"] += total
        else:
            per[_month_key(month)]["spent"] += total
            cats[category]["own"] += total
    shares = ExpenseShare.objects.filter(
        user=user, expense__nest__currency=currency, expense__date__range=(since, until)
    )
    for category, month, total in (
        shares.annotate(m=TruncMonth("expense__date"))
        .values_list("expense__category", "m")
        .annotate(t=Sum("amount_minor"))
        .order_by()
    ):
        per[_month_key(month)]["spent"] += total
        cats[category]["group"] += total
    return per, cats
