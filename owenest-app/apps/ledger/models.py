from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Transaction(models.Model):
    """Private income/expense record."""

    class Kind(models.TextChoices):
        INCOME = "income", "Gelir"
        EXPENSE = "expense", "Gider"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="transactions")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="TRY")
    category = models.CharField(max_length=40, blank=True)
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["owner", "-date"])]
        constraints = [models.CheckConstraint(condition=Q(amount_minor__gt=0), name="transaction_amount_positive")]

    def __str__(self):
        return f"{self.kind} {self.amount_minor}"
