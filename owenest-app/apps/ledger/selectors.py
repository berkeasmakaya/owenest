import calendar
from collections import defaultdict

from django.db.models import Sum

from apps.expenses.models import ExpenseShare
from apps.expenses.money import from_minor
from apps.savings.models import CashMove

from .models import SAVINGS_BUDGET, Budget, Transaction


def _empty():
    return {"income": 0, "own": 0, "group": 0, "categories": defaultdict(lambda: {"own": 0, "group": 0}), "daily": {}}


def month_overview(user, year, month):
    """Income, own spending and group shares for one month, per currency."""
    days = calendar.monthrange(year, month)[1]
    data = defaultdict(_empty)

    tx = Transaction.objects.filter(owner=user, date__year=year, date__month=month)
    for currency, kind, category, total in (
        tx.values_list("currency", "kind", "category").annotate(t=Sum("amount_minor")).order_by()
    ):
        row = data[currency]
        if kind == Transaction.Kind.INCOME:
            row["income"] += total
        else:
            row["own"] += total
            row["categories"][category]["own"] += total

    shares = ExpenseShare.objects.filter(user=user, expense__date__year=year, expense__date__month=month)
    for currency, category, total in (
        shares.values_list("expense__nest__currency", "expense__category").annotate(t=Sum("amount_minor")).order_by()
    ):
        data[currency]["group"] += total
        data[currency]["categories"][category]["group"] += total

    daily = defaultdict(lambda: defaultdict(int))
    for currency, day, total in (
        tx.filter(kind=Transaction.Kind.EXPENSE)
        .values_list("currency", "date")
        .annotate(t=Sum("amount_minor"))
        .order_by()
    ):
        daily[currency][day.day] += total
    for currency, day, total in (
        shares.values_list("expense__nest__currency", "expense__date").annotate(t=Sum("amount_minor")).order_by()
    ):
        daily[currency][day.day] += total

    budgets = defaultdict(dict)
    savings_target = None
    for b in Budget.objects.filter(owner=user):
        if b.category == SAVINGS_BUDGET:
            savings_target = b.amount_minor
            continue
        budgets[b.currency][b.category] = b.amount_minor
        data[b.currency]  # show budgeted currencies even with no spending

    result = []
    for currency in sorted(data, key=lambda c: (c != "TRY", c)):
        row = data[currency]
        spent = row["own"] + row["group"]
        cats = budgets[currency]
        keys = set(row["categories"]) | {k for k in cats if k}
        categories = sorted(
            (
                {
                    "category": key,
                    "own": from_minor(row["categories"][key]["own"]),
                    "group": from_minor(row["categories"][key]["group"]),
                    "total": from_minor(row["categories"][key]["own"] + row["categories"][key]["group"]),
                    "budget": from_minor(cats[key]) if key in cats else None,
                }
                for key in keys
            ),
            key=lambda c: -float(c["total"]),
        )
        running, series = 0, []
        for day in range(1, days + 1):
            running += daily[currency].get(day, 0)
            series.append(from_minor(running))
        result.append(
            {
                "currency": currency,
                "income": from_minor(row["income"]),
                "own_expense": from_minor(row["own"]),
                "group_expense": from_minor(row["group"]),
                "expense": from_minor(spent),
                "net": from_minor(row["income"] - spent),
                "budget": from_minor(cats[""]) if "" in cats else None,
                "categories": categories,
                "cumulative": series,
            }
        )
    moves = dict(
        CashMove.objects.filter(owner=user, date__year=year, date__month=month)
        .values_list("direction")
        .annotate(t=Sum("amount_minor"))
        .order_by()
    )
    saved = moves.get(CashMove.Direction.IN, 0) - moves.get(CashMove.Direction.OUT, 0)
    return {
        "month": f"{year:04d}-{month:02d}",
        "days": days,
        "currencies": result,
        "savings": {
            "moved": from_minor(saved),
            "target": from_minor(savings_target) if savings_target else None,
        },
    }


def group_shares(user, year, month, limit=200):
    rows = (
        ExpenseShare.objects.filter(user=user, expense__date__year=year, expense__date__month=month)
        .select_related("expense__nest")
        .prefetch_related("expense__payers__user")
        .order_by("-expense__date", "-expense_id")[:limit]
    )
    return [
        {
            "expense_id": s.expense_id,
            "nest_id": s.expense.nest_id,
            "nest_name": s.expense.nest.name,
            "title": s.expense.title,
            "category": s.expense.category,
            "date": s.expense.date.isoformat(),
            "currency": s.expense.nest.currency,
            "amount": from_minor(s.amount_minor),
            "paid_by_me": any(p.user_id == user.pk for p in s.expense.payers.all()),
            "paid_by": [p.user.label for p in s.expense.payers.all() if p.user_id != user.pk],
        }
        for s in rows
    ]
