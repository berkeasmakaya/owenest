from .models import Membership


def is_owner(user, nest):
    return Membership.objects.filter(nest=nest, user=user, role=Membership.Role.OWNER).exists()
