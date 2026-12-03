from dataclasses import dataclass, field

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.activity.services import record
from apps.core.exceptions import Conflict
from apps.nests.models import Nest
from apps.notifications.services import notify

from . import balances
from .allocation import (
    SplitError,
    check_payers,
    split_equal,
    split_exact,
    split_items,
    split_percent,
    split_shares,
)
from .models import Expense, ExpenseItem, ExpensePayer, ExpenseShare, Settlement
from .money import from_minor, to_minor


@dataclass
class Split:
    total: int
    payers: dict
    shares: dict
    inputs: dict = field(default_factory=dict)
    items: list = field(default_factory=list)


def _unique(user_ids, label):
    if len(user_ids) != len(set(user_ids)):
        raise SplitError(f"{label} listesinde aynı kişi birden fazla var.")
    return user_ids


def build_split(data, allowed_ids):
    """Validate input and compute exact minor-unit allocations."""
    split = data["split"]
    method = split["method"]
    inputs, items = {}, []

    if method == Expense.Method.ITEMIZED:
        items = [(i["name"], to_minor(i["amount"]), list(dict.fromkeys(i["participants"]))) for i in split["items"]]
        total, shares = split_items([(amount, people) for _, amount, people in items])
        if "amount" in data and to_minor(data["amount"]) != total:
            raise SplitError("Kalemler toplamı tutara eşit değil.", field="amount")
        involved = {u for _, _, people in items for u in people}
    else:
        total = to_minor(data["amount"])
        if method == Expense.Method.EQUAL:
            people = _unique(split["participants"], "Katılımcı")
            shares = split_equal(total, people)
            involved = set(people)
        else:
            entries = {e["user"]: e["value"] for e in split["entries"]}
            _unique([e["user"] for e in split["entries"]], "Pay")
            if method == Expense.Method.EXACT:
                shares = split_exact(total, {u: to_minor(v) for u, v in entries.items()})
            elif method == Expense.Method.PERCENT:
                shares = split_percent(total, entries)
            else:
                shares = split_shares(total, entries)
            inputs = entries
            involved = set(entries)

    payer_rows = data["payers"]
    _unique([p["user"] for p in payer_rows], "Ödeyen")
    if len(payer_rows) == 1 and "amount" not in payer_rows[0]:
        payers = {payer_rows[0]["user"]: total}
    elif any("amount" not in p for p in payer_rows):
        raise SplitError("Birden fazla ödeyen varsa her birinin tutarı girilmeli.", field="payers")
    else:
        payers = {p["user"]: to_minor(p["amount"]) for p in payer_rows}
    check_payers(total, payers)

    strangers = (involved | set(payers)) - set(allowed_ids)
    if strangers:
        raise SplitError("Sadece grup üyeleri harcamaya eklenebilir.")
    return Split(total=total, payers=payers, shares=shares, inputs=inputs, items=items)


def _as_validation_error(exc):
    return ValidationError({exc.field: [str(exc)]})


def _write_parts(expense, split):
    ExpensePayer.objects.bulk_create(
        ExpensePayer(expense=expense, user_id=u, amount_minor=a) for u, a in split.payers.items()
    )
    ExpenseShare.objects.bulk_create(
        ExpenseShare(expense=expense, user_id=u, amount_minor=a, input_value=split.inputs.get(u))
        for u, a in split.shares.items()
    )
    for position, (name, amount, people) in enumerate(split.items):
        item = ExpenseItem.objects.create(expense=expense, name=name, amount_minor=amount, position=position)
        item.participants.set(people)


def _involved(expense):
    payer_ids = set(expense.payers.values_list("user_id", flat=True))
    return payer_ids | set(expense.shares.values_list("user_id", flat=True))


def _parts(expense):
    """Who paid and who owes what, keyed by user id."""
    return {
        "payers": {str(p.user_id): from_minor(p.amount_minor) for p in expense.payers.all()},
        "shares": {str(s.user_id): from_minor(s.amount_minor) for s in expense.shares.all() if s.amount_minor},
    }


def _notify_expense(expense, actor, verb, user_ids, **extra):
    notify(
        user_ids,
        verb,
        nest=expense.nest,
        actor=actor,
        expense_id=expense.pk,
        title=expense.title,
        amount=from_minor(expense.amount_minor),
        note=expense.note,
        **_parts(expense),
        **extra,
    )


def _summary(expense):
    return {
        "title": expense.title,
        "amount": from_minor(expense.amount_minor),
        "method": expense.split_method,
        "category": expense.category,
        "date": expense.date.isoformat(),
        "note": expense.note,
        **_parts(expense),
    }


def _lock_nest(nest_id):
    """Serialize money writes per nest."""
    Nest.objects.select_for_update().only("pk").get(pk=nest_id)


def _member_ids(nest):
    return list(nest.memberships.values_list("user_id", flat=True))


@transaction.atomic
def create_expense(nest, actor, data, *, quiet=False):
    _lock_nest(nest.pk)
    try:
        split = build_split(data, _member_ids(nest))
    except SplitError as exc:
        raise _as_validation_error(exc) from exc
    expense = Expense.objects.create(
        nest=nest,
        title=data["title"],
        category=data["category"],
        note=data["note"],
        amount_minor=split.total,
        split_method=data["split"]["method"],
        created_by=actor,
        **({"date": data["date"]} if "date" in data else {}),
    )
    _write_parts(expense, split)
    record(nest, actor, "expense.created", expense.pk, **_summary(expense))
    if not quiet:
        _notify_expense(expense, actor, "expense.created", _involved(expense))
    balances.invalidate(nest.pk)
    return expense


@transaction.atomic
def update_expense(expense, actor, data):
    _lock_nest(expense.nest_id)
    expense = Expense.objects.select_for_update().get(pk=expense.pk)
    if data.get("version") != expense.version:
        raise Conflict()
    # Former members already on this expense may stay on it.
    existing = set(expense.payers.values_list("user_id", flat=True)) | set(
        expense.shares.values_list("user_id", flat=True)
    )
    try:
        split = build_split(data, set(_member_ids(expense.nest)) | existing)
    except SplitError as exc:
        raise _as_validation_error(exc) from exc

    before = _summary(expense)
    before_people = _involved(expense)
    for name in ("title", "category", "note", "date"):
        if name in data:
            setattr(expense, name, data[name])
    expense.amount_minor = split.total
    expense.split_method = data["split"]["method"]
    expense.version += 1
    expense.save()
    expense.payers.all().delete()
    expense.shares.all().delete()
    expense.items.all().delete()
    _write_parts(expense, split)
    record(expense.nest, actor, "expense.updated", expense.pk, before=before, after=_summary(expense))
    _notify_expense(expense, actor, "expense.updated", before_people | _involved(expense))
    balances.invalidate(expense.nest_id)
    return expense


@transaction.atomic
def delete_expense(expense, actor):
    _lock_nest(expense.nest_id)
    _notify_expense(expense, actor, "expense.deleted", _involved(expense))
    record(expense.nest, actor, "expense.deleted", expense.pk, **_summary(expense))
    nest_id = expense.nest_id
    expense.delete()
    balances.invalidate(nest_id)


@transaction.atomic
def record_settlement(nest, actor, data):
    _lock_nest(nest.pk)
    payer, receiver, amount = data["from_user"], data["to_user"], to_minor(data["amount"])
    members = set(_member_ids(nest))
    if payer == receiver:
        raise ValidationError({"to_user": ["Kişi kendine ödeme yapamaz."]})
    if not {payer, receiver} <= members:
        raise ValidationError({"non_field_errors": ["İki taraf da grubun üyesi olmalı."]})
    if actor.pk not in (payer, receiver):
        raise ValidationError({"non_field_errors": ["Ödemeyi sadece ödeyen ya da alan kişi kaydedebilir."]})

    net = balances.compute_totals(nest.pk)
    debt = -balances.net_of(net[payer]) if payer in net else 0
    credit = balances.net_of(net[receiver]) if receiver in net else 0
    limit = min(debt, credit)
    if amount > limit:
        raise ValidationError({"amount": [f"En fazla {from_minor(max(limit, 0))} ödenebilir."]})

    settlement = Settlement.objects.create(
        nest=nest,
        from_user_id=payer,
        to_user_id=receiver,
        amount_minor=amount,
        note=data["note"],
        created_by=actor,
        **({"date": data["date"]} if "date" in data else {}),
    )
    record(
        nest,
        actor,
        "settlement.created",
        settlement.pk,
        amount=from_minor(amount),
        from_user=payer,
        to_user=receiver,
        note=settlement.note,
    )
    notify(
        [payer, receiver],
        "settlement.created",
        nest=nest,
        actor=actor,
        amount=from_minor(amount),
        from_user=payer,
        to_user=receiver,
    )
    balances.invalidate(nest.pk)
    return settlement


@transaction.atomic
def delete_settlement(settlement, actor):
    record(
        settlement.nest,
        actor,
        "settlement.deleted",
        settlement.pk,
        amount=from_minor(settlement.amount_minor),
        from_user=settlement.from_user_id,
        to_user=settlement.to_user_id,
    )
    nest_id = settlement.nest_id
    settlement.delete()
    balances.invalidate(nest_id)
