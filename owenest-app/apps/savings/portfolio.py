from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from apps.expenses.money import from_minor

from .models import Asset, CashMove, Goal, Price, Trade


class OversellError(ValueError):
    def __init__(self, held, when):
        super().__init__(f"{when:%d.%m.%Y} tarihinde elinde {held.normalize():f} vardı, fazlası satılamaz.")


@dataclass
class Position:
    quantity: Decimal = Decimal(0)
    cost_minor: int = 0  # remaining cost basis incl. fees
    realized_minor: int = 0
    trades: list = field(default_factory=list)

    @property
    def avg_price(self):
        return (Decimal(self.cost_minor) / 100 / self.quantity) if self.quantity else None


def replay(trades):
    """Weighted-average cost, oldest trade first; raises on overselling."""
    pos = Position()
    for t in sorted(trades, key=lambda t: (t.date, t.created_at or timezone.now(), t.pk or 0)):
        if t.side == Trade.Side.BUY:
            pos.quantity += t.quantity
            pos.cost_minor += t.gross_minor + t.fee_minor
        else:
            if t.quantity > pos.quantity:
                raise OversellError(pos.quantity, t.date)
            basis = round(pos.cost_minor * t.quantity / pos.quantity)
            pos.cost_minor -= basis
            pos.quantity -= t.quantity
            pos.realized_minor += t.gross_minor - t.fee_minor - basis
        pos.trades.append(t)
    return pos


def cash_minor(user):
    moves = dict(
        CashMove.objects.filter(owner=user).values_list("direction").annotate(t=Sum("amount_minor")).order_by()
    )
    total = moves.get(CashMove.Direction.IN, 0) - moves.get(CashMove.Direction.OUT, 0)
    return total + sum(t.cash_minor for t in Trade.objects.filter(owner=user))


def price_for(asset, prices):
    """(price, source, at) preferring the market price over a manual one."""
    market = prices.get((asset.kind, asset.code))
    manual = (asset.manual_price, "manual", asset.manual_price_at) if asset.manual_price else None
    if market and (not manual or market.fetched_at >= (asset.manual_price_at or market.fetched_at)):
        return market.price, market.source, market.fetched_at
    return manual or (None, None, None)


def _months_left(deadline, today):
    return max(1, (deadline.year - today.year) * 12 + deadline.month - today.month + (deadline.day >= today.day))


def summary(user, today: date | None = None):
    today = today or timezone.localdate()
    assets = list(Asset.objects.filter(owner=user).prefetch_related("trades"))
    prices = {(p.kind, p.code): p for p in Price.objects.filter(code__in=[a.code for a in assets])}
    rows, value_total, cost_total, realized_total = [], 0, 0, 0
    for a in assets:
        pos = replay(a.trades.all())
        price, source, at = price_for(a, prices)
        value = round(pos.quantity * price * 100) if price is not None else pos.cost_minor
        unrealized = value - pos.cost_minor if price is not None else None
        value_total += value
        cost_total += pos.cost_minor
        realized_total += pos.realized_minor
        market = prices.get((a.kind, a.code))
        rows.append(
            {
                "id": a.pk,
                "kind": a.kind,
                "code": a.code,
                "name": a.name,
                "quantity": f"{pos.quantity.normalize():f}",
                "avg_price": f"{pos.avg_price:.4f}" if pos.avg_price is not None else None,
                "cost": from_minor(pos.cost_minor),
                "price": f"{price:.4f}" if price is not None else None,
                "price_source": source,
                "price_at": at.isoformat() if at else None,
                "change_pct": str(market.change_pct) if market and market.change_pct is not None else None,
                "manual_price": f"{a.manual_price:.4f}" if a.manual_price else None,
                "value": from_minor(value),
                "unrealized": from_minor(unrealized) if unrealized is not None else None,
                "realized": from_minor(pos.realized_minor),
                "open": pos.quantity > 0,
            }
        )
    rows.sort(key=lambda r: (not r["open"], -float(r["value"])))
    cash = cash_minor(user)
    total = cash + value_total
    goals = []
    for g in Goal.objects.filter(owner=user).order_by("deadline", "pk"):
        left = max(0, g.target_minor - total)
        monthly = round(left / _months_left(g.deadline, today)) if g.deadline and left and g.deadline >= today else None
        goals.append(
            {
                "id": g.pk,
                "title": g.title,
                "target": from_minor(g.target_minor),
                "deadline": g.deadline.isoformat() if g.deadline else None,
                "left": from_minor(left),
                "progress": min(1.0, total / g.target_minor) if total > 0 else 0.0,
                "monthly_needed": from_minor(monthly) if monthly else None,
            }
        )
    return {
        "cash": from_minor(cash),
        "value": from_minor(value_total),
        "cost": from_minor(cost_total),
        "unrealized": from_minor(value_total - cost_total),
        "realized": from_minor(realized_total),
        "total": from_minor(total),
        "assets": rows,
        "goals": goals,
    }
