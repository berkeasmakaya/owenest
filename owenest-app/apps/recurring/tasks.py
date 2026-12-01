from celery import shared_task
from django.utils import timezone

from .models import RecurringExpense
from .services import run_one


@shared_task(ignore_result=True)
def run_due():
    today = timezone.localdate()
    for pk in RecurringExpense.objects.filter(active=True, next_run__lte=today).values_list("pk", flat=True):
        run_one(pk, today)
