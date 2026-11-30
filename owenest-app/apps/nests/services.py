from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.activity.services import record
from apps.expenses import balances
from apps.expenses.money import from_minor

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
