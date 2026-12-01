from django.db import transaction

from .models import Notification, NotificationSettings

# Which preference switch controls each verb.
TOPICS = {
    "expense.created": "expenses",
    "expense.updated": "expenses",
    "expense.deleted": "expenses",
    "recurring.created": "expenses",
    "recurring.failed": "expenses",
    "settlement.created": "payments",
    "reminder.weekly": "reminders",
    "reminder.nudge": "reminders",
    "member.joined": "group",
}


def _opted_out(user_ids, topic):
    return set(
        NotificationSettings.objects.filter(user_id__in=user_ids, **{topic: False}).values_list("user_id", flat=True)
    )


def notify(user_ids, verb, *, nest=None, actor=None, **data):
    """Store in-app notifications and queue delivery after commit."""
    recipients = {uid for uid in user_ids if uid and (actor is None or uid != actor.pk)}
    recipients -= _opted_out(recipients, TOPICS[verb])
    if not recipients:
        return []
    created = Notification.objects.bulk_create(
        Notification(user_id=uid, verb=verb, nest=nest, actor=actor, data=data) for uid in sorted(recipients)
    )
    ids = [n.pk for n in created]

    def queue():
        from .tasks import deliver

        deliver.delay(ids)

    transaction.on_commit(queue)
    return created
