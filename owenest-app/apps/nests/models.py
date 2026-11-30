import secrets

from django.conf import settings
from django.db import models


def new_invite_code():
    return secrets.token_urlsafe(9)


class Nest(models.Model):
    """A home or an event."""

    class Kind(models.TextChoices):
        HOME = "home", "Ev"
        EVENT = "event", "Etkinlik"

    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.HOME)
    currency = models.CharField(max_length=3, default="TRY")
    invite_code = models.CharField(max_length=16, unique=True, default=new_invite_code)
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, through="Membership", related_name="nests")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Sahip"
        MEMBER = "member", "Üye"

    nest = models.ForeignKey(Nest, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["nest", "user"], name="unique_nest_member")]

    def __str__(self):
        return f"{self.user_id} in {self.nest_id} ({self.role})"
