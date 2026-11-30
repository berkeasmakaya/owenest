from collections import defaultdict
from decimal import ROUND_DOWN, Decimal

from django.db.models import Sum

from apps.accounts.serializers import MemberSerializer

from .models import Expense, ExpenseShare, Settlement

CENT = Decimal("0.01")


def split_equally(total, user_ids):
    """Equal split; leftover cents go first."""
    count = len(user_ids)
    base = (total / count).quantize(CENT, rounding=ROUND_DOWN)
    leftover = int((total - base * count) / CENT)
    return {uid: base + (CENT if i < leftover else 0) for i, uid in enumerate(user_ids)}


def net_balances(nest):
    """Positive: owed to user. Negative: user owes."""
    net = defaultdict(Decimal)
    for row in Expense.objects.filter(nest=nest).values("paid_by").annotate(s=Sum("amount")):
        net[row["paid_by"]] += row["s"]
    for row in ExpenseShare.objects.filter(expense__nest=nest).values("user").annotate(s=Sum("amount")):
        net[row["user"]] -= row["s"]
    for row in Settlement.objects.filter(nest=nest).values("from_user", "to_user", "amount"):
        net[row["from_user"]] += row["amount"]
        net[row["to_user"]] -= row["amount"]
    return net


def simplify_debts(net):
    """Greedy matching keeps transfer count low."""
    debtors = sorted(((-v, u) for u, v in net.items() if v < 0), reverse=True)
    creditors = sorted(((v, u) for u, v in net.items() if v > 0), reverse=True)
    transfers = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        owe, debtor = debtors[i]
        due, creditor = creditors[j]
        pay = min(owe, due)
        transfers.append({"from": debtor, "to": creditor, "amount": pay})
        debtors[i] = (owe - pay, debtor)
        creditors[j] = (due - pay, creditor)
        if debtors[i][0] == 0:
            i += 1
        if creditors[j][0] == 0:
            j += 1
    return transfers


def money(value):
    return str(Decimal(value).quantize(CENT))


def nest_balances(nest):
    from apps.accounts.models import User

    members = list(nest.members.all())
    net = net_balances(nest)
    # Former members can still be owed or owe money.
    known = {u.id for u in members}
    former = User.objects.filter(pk__in=[uid for uid, v in net.items() if v and uid not in known])
    users = {u.id: MemberSerializer(u).data for u in [*members, *former]}
    return {
        "currency": nest.currency,
        "members": [{"user": users[u.id], "net": money(net.get(u.id, 0))} for u in members],
        "transfers": [
            {"from": users.get(t["from"]), "to": users.get(t["to"]), "amount": money(t["amount"])}
            for t in simplify_debts(net)
        ],
    }
