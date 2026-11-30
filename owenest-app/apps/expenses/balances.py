from collections import defaultdict

from django.core.cache import cache
from django.db import transaction
from django.db.models import Sum

from apps.accounts.models import User
from apps.accounts.serializers import MemberSerializer

from .allocation import simplify_debts
from .models import ExpensePayer, ExpenseShare, Settlement
from .money import from_minor

CACHE_TTL = 60 * 60


def _key(nest_id):
    return f"nest:{nest_id}:totals"


def _sum_by(qs, field):
    return qs.values_list(field).annotate(total=Sum("amount_minor")).order_by()


def compute_totals(nest_id):
    """{user: {paid, share, sent, received}} in minor units."""
    totals = defaultdict(lambda: {"paid": 0, "share": 0, "sent": 0, "received": 0})
    for uid, total in _sum_by(ExpensePayer.objects.filter(expense__nest_id=nest_id), "user"):
        totals[uid]["paid"] = total
    for uid, total in _sum_by(ExpenseShare.objects.filter(expense__nest_id=nest_id), "user"):
        totals[uid]["share"] = total
    settlements = Settlement.objects.filter(nest_id=nest_id)
    for uid, total in _sum_by(settlements, "from_user"):
        totals[uid]["sent"] = total
    for uid, total in _sum_by(settlements, "to_user"):
        totals[uid]["received"] = total
    return dict(totals)


def get_totals(nest_id):
    return cache.get_or_set(_key(nest_id), lambda: compute_totals(nest_id), CACHE_TTL)


def invalidate(nest_id):
    # Now, and again after commit to drop reads that raced the write.
    cache.delete(_key(nest_id))
    transaction.on_commit(lambda: cache.delete(_key(nest_id)))


def net_of(t):
    return t["paid"] - t["share"] + t["sent"] - t["received"]


def get_net(nest_id):
    return {uid: net_of(t) for uid, t in get_totals(nest_id).items()}


def user_nets(user, nest_ids):
    """Net per nest for one user, in four grouped queries."""
    nets = dict.fromkeys(nest_ids, 0)

    def add(qs, nest_field, sign):
        for nest_id, total in _sum_by(qs, nest_field):
            nets[nest_id] += sign * total

    add(ExpensePayer.objects.filter(user=user, expense__nest_id__in=nest_ids), "expense__nest_id", 1)
    add(ExpenseShare.objects.filter(user=user, expense__nest_id__in=nest_ids), "expense__nest_id", -1)
    add(Settlement.objects.filter(from_user=user, nest_id__in=nest_ids), "nest_id", 1)
    add(Settlement.objects.filter(to_user=user, nest_id__in=nest_ids), "nest_id", -1)
    return nets


def nest_balances(nest):
    totals = get_totals(nest.pk)
    members = list(nest.members.all())
    member_ids = {u.pk for u in members}
    former = [u for u in User.objects.filter(pk__in=set(totals) - member_ids) if net_of(totals[u.pk])]
    people = {u.pk: MemberSerializer(u).data for u in [*members, *former]}
    empty = {"paid": 0, "share": 0, "sent": 0, "received": 0}

    def row(user, is_member):
        t = totals.get(user.pk, empty)
        return {
            "user": people[user.pk],
            "is_member": is_member,
            "paid": from_minor(t["paid"]),
            "share": from_minor(t["share"]),
            "net": from_minor(net_of(t)),
        }

    net = {uid: net_of(t) for uid, t in totals.items()}
    return {
        "currency": nest.currency,
        "members": [row(u, True) for u in members] + [row(u, False) for u in former],
        "transfers": [
            {"from": people[a], "to": people[b], "amount": from_minor(amount)} for a, b, amount in simplify_debts(net)
        ],
    }
