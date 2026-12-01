import logging

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.expenses import services as expense_services
from apps.expenses.serializers import ExpenseInput
from apps.notifications.services import notify

from .models import RecurringExpense, next_occurrence

log = logging.getLogger(__name__)
MAX_CATCH_UP = 3


def _expense_data(recurring, run_date):
    data = ExpenseInput(data={**recurring.template, "title": recurring.title, "date": run_date.isoformat()})
    data.is_valid(raise_exception=True)
    return data.validated_data


def validate_template(nest, actor, title, template):
    """Dry-run the split so a broken template is rejected up front."""
    data = ExpenseInput(data={**template, "title": title})
    data.is_valid(raise_exception=True)
    members = list(nest.memberships.values_list("user_id", flat=True))
    try:
        expense_services.build_split(data.validated_data, members)
    except expense_services.SplitError as exc:
        raise ValidationError({exc.field: [str(exc)]}) from exc


def run_one(recurring_id, today=None):
    today = today or timezone.localdate()
    with transaction.atomic():
        r = (
            RecurringExpense.objects.select_for_update(skip_locked=True)
            .select_related("nest", "created_by")
            .filter(pk=recurring_id, active=True, next_run__lte=today)
            .first()
        )
        if r is None:
            return 0
        created = 0
        while r.next_run <= today and created < MAX_CATCH_UP:
            if not r.nest.memberships.filter(user=r.created_by).exists():
                return _stop(r, "Oluşturan kişi artık grupta değil.")
            try:
                with transaction.atomic():
                    expense = expense_services.create_expense(r.nest, r.created_by, _expense_data(r, r.next_run))
            except ValidationError as exc:
                return _stop(r, _message(exc))
            notify([r.created_by_id], "recurring.created", nest=r.nest, expense_id=expense.pk, title=r.title)
            r.next_run = next_occurrence(r.day_of_month, r.next_run)
            created += 1
        if r.next_run <= today:
            r.next_run = next_occurrence(r.day_of_month, today)
        r.last_error = ""
        r.save(update_fields=["next_run", "last_error"])
        return created


def _message(exc):
    detail = exc.detail
    while isinstance(detail, dict | list) and detail:
        detail = next(iter(detail.values())) if isinstance(detail, dict) else detail[0]
    return str(detail)[:300]


def _stop(r, reason):
    r.active = False
    r.last_error = reason
    r.save(update_fields=["active", "last_error"])
    notify([r.created_by_id], "recurring.failed", nest=r.nest, title=r.title, reason=reason)
    log.warning("Recurring expense %s stopped: %s", r.pk, reason)
    return 0
