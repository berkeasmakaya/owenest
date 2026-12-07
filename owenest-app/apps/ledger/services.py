from django.db import transaction
from django.utils import timezone

from .models import Plan, Transaction, add_months


def run_plan(plan_id, today=None):
    """Create every occurrence due up to today; returns how many were made."""
    today = today or timezone.localdate()
    with transaction.atomic():
        plan = Plan.objects.select_for_update().filter(pk=plan_id, active=True, next_run__lte=today).first()
        if plan is None:
            return 0
        made = 0
        while plan.active and plan.next_run <= today:
            Transaction.objects.create(
                owner_id=plan.owner_id,
                kind=plan.kind,
                title=plan.title,
                category=plan.category,
                currency=plan.currency,
                amount_minor=plan.share(plan.done),
                date=plan.next_run,
                plan=plan,
                card_id=plan.card_id,
                seq=plan.done + 1,
            )
            plan.done += 1
            made += 1
            plan.next_run = add_months(plan.start_date, plan.done)
            if plan.finished:
                plan.active = False
        plan.save(update_fields=["done", "next_run", "active"])
    return made


def run_due_for(user, today=None):
    today = today or timezone.localdate()
    for pk in Plan.objects.filter(owner=user, active=True, next_run__lte=today).values_list("pk", flat=True):
        run_plan(pk, today)
