from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

EXPENSE_CATEGORIES = [
    ("rent", "Kira"),
    ("bill", "Fatura"),
    ("grocery", "Market"),
    ("food", "Yemek"),
    ("transport", "Ulaşım"),
    ("health", "Sağlık"),
    ("clothing", "Giyim"),
    ("subscription", "Abonelik"),
    ("education", "Eğitim"),
    ("home", "Ev eşyası"),
    ("fun", "Eğlence"),
    ("travel", "Seyahat"),
    ("other", "Diğer"),
]
INCOME_CATEGORIES = [
    ("salary", "Maaş"),
    ("side", "Ek gelir"),
    ("scholarship", "Burs"),
    ("gift", "Hediye"),
    ("refund", "Geri ödeme"),
    ("other_income", "Diğer gelir"),
]
CATEGORY_LABELS = dict(EXPENSE_CATEGORIES + INCOME_CATEGORIES)


class Transaction(models.Model):
    """Private income/expense record."""

    class Kind(models.TextChoices):
        INCOME = "income", "Gelir"
        EXPENSE = "expense", "Gider"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="transactions")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="TRY")
    category = models.CharField(max_length=20, default="other")
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["owner", "-date"])]
        constraints = [models.CheckConstraint(condition=Q(amount_minor__gt=0), name="transaction_amount_positive")]

    def __str__(self):
        return f"{self.kind} {self.amount_minor}"


class Budget(models.Model):
    """Monthly spending limit; blank category means the overall limit."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="budgets")
    category = models.CharField(max_length=20, blank=True)
    currency = models.CharField(max_length=3, default="TRY")
    amount_minor = models.BigIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "category", "currency"], name="unique_budget"),
            models.CheckConstraint(condition=Q(amount_minor__gt=0), name="budget_amount_positive"),
        ]

    def __str__(self):
        return f"{self.category or 'total'} {self.amount_minor}"
