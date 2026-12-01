from celery import shared_task

from apps.expenses import balances
from apps.expenses.money import from_minor
from apps.nests.models import Nest

from .channels import CHANNELS
from .models import Notification
from .services import notify


@shared_task(ignore_result=True)
def deliver(notification_ids):
    notifications = list(Notification.objects.filter(pk__in=notification_ids).select_related("nest", "actor"))
    for channel in CHANNELS:
        channel(notifications)


@shared_task(ignore_result=True)
def weekly_debt_reminders():
    for nest in Nest.objects.filter(is_archived=False).only("pk", "name", "currency"):
        member_ids = set(nest.memberships.values_list("user_id", flat=True))
        for user_id, net in balances.get_net(nest.pk).items():
            if net < 0 and user_id in member_ids:
                notify([user_id], "reminder.weekly", nest=nest, amount=from_minor(-net), currency=nest.currency)
