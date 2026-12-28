"""Credit card statements: which bill a purchase lands on and when it is paid.

A purchase on or before the statement day joins that month's statement;
later ones join next month's. The bill is assumed paid in full on the due
day unless the user set another day.
"""

import calendar
from collections import defaultdict
from datetime import date

from django.db.models import Count, Sum

from apps.expenses.money import from_minor

from .models import Card, CardPayment, Transaction


def _on(year, month, day):
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def _next(year, month):
    return (year, month + 1) if month < 12 else (year + 1, 1)


def closing_for(card, day):
    """Statement date that includes a purchase made on `day`."""
    closing = _on(day.year, day.month, card.statement_day)
    if day <= closing:
        return closing
    return _on(*_next(day.year, day.month), card.statement_day)


def due_for(card, closing):
    due = _on(closing.year, closing.month, card.due_day)
    if due > closing:
        return due
    return _on(*_next(closing.year, closing.month), card.due_day)


def statements(cards):
    """{card_id: [statement, ...]} oldest first; amounts in minor units."""
    cards = {c.pk: c for c in cards}
    if not cards:
        return {}
    totals = defaultdict(lambda: [0, 0])
    rows = (
        Transaction.objects.filter(card_id__in=cards, kind=Transaction.Kind.EXPENSE)
        .values_list("card_id", "date")
        .annotate(t=Sum("amount_minor"), n=Count("pk"))
        .order_by()
    )
    for card_id, day, total, count in rows:
        key = (card_id, closing_for(cards[card_id], day))
        totals[key][0] += total
        totals[key][1] += count
    paid = {(p.card_id, p.closing): p.paid_on for p in CardPayment.objects.filter(card_id__in=cards)}

    out = defaultdict(list)
    for (card_id, closing), (total, count) in sorted(totals.items(), key=lambda kv: kv[0][1]):
        card = cards[card_id]
        due = due_for(card, closing)
        out[card_id].append({
            "card": card, "closing": closing, "due": due, "paid_on": paid.get((card_id, closing), due),
            "custom": (card_id, closing) in paid, "amount": total, "count": count,
        })  # fmt: skip
    return out


def user_statements(user):
    return statements(Card.objects.filter(owner=user))


def card_debts(user, today):
    """Every card with its unpaid statements; totals per currency."""
    cards = list(Card.objects.filter(owner=user))
    by_card = statements(cards)
    totals = defaultdict(int)
    out = []
    for card in cards:
        open_rows = [s for s in by_card.get(card.pk, []) if s["paid_on"] > today]
        debt = sum(s["amount"] for s in open_rows)
        totals[card.currency] += debt
        out.append({
            "id": card.pk, "name": card.name, "currency": card.currency,
            "statement_day": card.statement_day, "due_day": card.due_day, "debt": from_minor(debt),
            "statements": [statement_json(s, today) for s in open_rows],
        })  # fmt: skip
    return {"cards": out, "totals": {c: from_minor(v) for c, v in totals.items()}}


def statement_json(s, today):
    return {
        "closing": s["closing"].isoformat(),
        "due": s["due"].isoformat(),
        "paid_on": s["paid_on"].isoformat(),
        "custom": s["custom"],
        "closed": s["closing"] < today,
        "amount": from_minor(s["amount"]),
        "count": s["count"],
    }


def card_history(card, today, limit=24):
    """Statements of one card, newest first, each with its purchases."""
    rows = list(reversed(statements([card]).get(card.pk, [])))[:limit]
    if not rows:
        return []
    oldest = rows[-1]["closing"]
    start = date(
        oldest.year - 1 if oldest.month == 1 else oldest.year, 12 if oldest.month == 1 else oldest.month - 1, 1
    )
    by_closing = defaultdict(list)
    txs = Transaction.objects.filter(card=card, kind=Transaction.Kind.EXPENSE, date__gte=start).select_related("plan")
    for t in txs.order_by("-date", "-pk"):
        by_closing[closing_for(card, t.date)].append(t)
    return [
        {**statement_json(s, today), "paid": s["paid_on"] <= today, "items": by_closing[s["closing"]]} for s in rows
    ]
