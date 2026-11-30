from .models import Membership


def is_owner(user, nest):
    return Membership.objects.filter(nest=nest, user=user, role=Membership.Role.OWNER).exists()


def can_edit_record(user, record):
    """Creator of an expense/settlement, or the nest owner."""
    return record.created_by_id == user.pk or is_owner(user, record.nest)
