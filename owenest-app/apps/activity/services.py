from .models import Activity


def record(nest, actor, verb, target_id=None, **data):
    Activity.objects.create(nest=nest, actor=actor, verb=verb, target_id=target_id, data=data)
