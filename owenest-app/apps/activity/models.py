from django.conf import settings
from django.db import models

from apps.nests.models import Nest


class Activity(models.Model):
    """Append-only log of money changes in a nest."""

    nest = models.ForeignKey(Nest, on_delete=models.CASCADE, related_name="activities")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    verb = models.CharField(max_length=40)
    target_id = models.BigIntegerField(null=True)
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["nest", "-created_at"])]

    def __str__(self):
        return f"{self.verb} #{self.target_id}"
