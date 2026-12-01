from django.core.cache import cache
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.activity.services import record
from apps.expenses import balances
from apps.expenses.allocation import simplify_debts
from apps.expenses.money import from_minor
from apps.notifications.services import notify

from .models import Membership, Nest


def _lock(nest):
    return Nest.objects.select_for_update().get(pk=nest.pk)


def _require_settled(nest, user_id, who):
    net = balances.net_of(
        balances.compute_totals(nest.pk).get(user_id, {"paid": 0, "share": 0, "sent": 0, "received": 0})
    )
    if net:
        state = "alacağı" if net > 0 else "borcu"
        raise ValidationError(
            {"non_field_errors": [f"{who} {from_minor(abs(net))} {nest.currency} {state} var; önce hesaplaşılmalı."]}
        )


def _membership(nest, user_id):
    membership = Membership.objects.filter(nest=nest, user_id=user_id).first()
    if membership is None:
        raise ValidationError({"user": ["Bu kişi grubun üyesi değil."]})
    return membership


@transaction.atomic
def leave(nest, user):
    nest = _lock(nest)
    membership = _membership(nest, user.pk)
    if membership.role == Membership.Role.OWNER:
        raise ValidationError({"non_field_errors": ["Grup sahibi ayrılmadan önce sahipliği devretmeli."]})
    _require_settled(nest, user.pk, "Senin")
    membership.delete()
    record(nest, user, "member.left", user.pk)


@transaction.atomic
def remove_member(nest, actor, user_id):
    nest = _lock(nest)
    if user_id == actor.pk:
        raise ValidationError({"user": ["Kendini çıkaramazsın; gruptan ayrılmayı kullan."]})
    membership = _membership(nest, user_id)
    _require_settled(nest, user_id, "Bu üyenin")
    membership.delete()
    record(nest, actor, "member.removed", user_id)


@transaction.atomic
def transfer_ownership(nest, actor, user_id):
    nest = _lock(nest)
    current = _membership(nest, actor.pk)
    if current.role != Membership.Role.OWNER:
        raise PermissionDenied("Bu işlemi sadece grup sahibi yapabilir.")
    target = _membership(nest, user_id)
    current.role, target.role = Membership.Role.MEMBER, Membership.Role.OWNER
    Membership.objects.bulk_update([current, target], ["role"])
    record(nest, actor, "owner.changed", user_id)


@transaction.atomic
def delete_nest(nest):
    nest = _lock(nest)
    if any(balances.get_net(nest.pk).values()):
        raise ValidationError(
            {"non_field_errors": ["Açık borçlar varken grup silinemez; önce hesaplaşın ya da arşivleyin."]}
        )
    nest.delete()


def join(nest, user):
    membership, created = Membership.objects.get_or_create(nest=nest, user=user)
    if created:
        others = nest.memberships.exclude(user=user).values_list("user_id", flat=True)
        notify(list(others), "member.joined", nest=nest, actor=user)
    return membership


def nudge(nest, actor, debtor_id):
    """Creditor reminds one debtor; at most once a day per pair."""
    if debtor_id == actor.pk or not nest.memberships.filter(user_id=debtor_id).exists():
        raise ValidationError({"user": ["Bu kişi grubun üyesi değil."]})
    owed = sum(a for d, c, a in simplify_debts(balances.get_net(nest.pk)) if d == debtor_id and c == actor.pk)
    if not owed:
        raise ValidationError({"user": ["Bu kişinin sana ödemesi gereken bir tutar görünmüyor."]})
    if not cache.add(f"nudge:{nest.pk}:{actor.pk}:{debtor_id}", 1, 60 * 60 * 24):
        raise ValidationError({"user": ["Bugün bu kişiye zaten hatırlatma gönderdin."]})
    notify([debtor_id], "reminder.nudge", nest=nest, actor=actor, amount=from_minor(owed), currency=nest.currency)
