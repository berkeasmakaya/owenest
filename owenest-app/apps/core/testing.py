from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.nests.models import Membership, Nest

VALID_IBAN = "TR330006100519786457841326"


def make_user(username, **extra):
    return User.objects.create_user(username, email=f"{username}@example.com", password="Str0ng-pass!", **extra)


def make_nest(owner, *members, **extra):
    nest = Nest.objects.create(name="Ev", created_by=owner, **extra)
    Membership.objects.create(nest=nest, user=owner, role=Membership.Role.OWNER)
    for user in members:
        Membership.objects.create(nest=nest, user=user)
    return nest


def client_for(user=None):
    client = APIClient()
    if user:
        client.force_authenticate(user)
    return client
