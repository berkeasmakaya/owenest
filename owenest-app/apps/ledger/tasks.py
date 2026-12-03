from celery import shared_task
from django.utils import timezone

from .models import Plan
from .services import run_plan


@shared_task(ignore_result=True)
def run_due_plans():
    today = timezone.localdate()
    for pk in Plan.objects.filter(active=True, next_run__lte=today).values_list("pk", flat=True):
        run_plan(pk, today)
