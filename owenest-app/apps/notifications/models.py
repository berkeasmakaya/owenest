from django.conf import settings
from django.db import models

from apps.nests.models import Nest

USER = settings.AUTH_USER_MODEL


class Notification(models.Model):
    nest = models.ForeignKey(Nest, on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(USER, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    verb = models.CharField(max_length=40)
    data = models.JSONField(default=dict)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["user", "read_at"]),
        ]

    def __str__(self):
        return f"{self.verb} -> {self.user_id}"


class NotificationSettings(models.Model):
    user = models.OneToOneField(USER, on_delete=models.CASCADE, related_name="notification_settings")
    expenses = models.BooleanField(default=True)
    payments = models.BooleanField(default=True)
    reminders = models.BooleanField(default=True)
    group = models.BooleanField(default=True)

    def __str__(self):
        return f"settings {self.user_id}"


class PushDevice(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="push_devices")
    token = models.CharField(max_length=512, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"device {self.user_id}"
