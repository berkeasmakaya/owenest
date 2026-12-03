import calendar
from datetime import date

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
    ("tech", "Teknoloji"),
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
SAVINGS_BUDGET = "_savings"  # monthly amount to set aside, TRY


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
    title = models.CharField(max_length=120, blank=True)
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    plan = models.ForeignKey("Plan", on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions")
    seq = models.PositiveSmallIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["owner", "-date"])]
        constraints = [
            models.CheckConstraint(condition=Q(amount_minor__gt=0), name="transaction_amount_positive"),
            models.UniqueConstraint(fields=["plan", "seq"], name="unique_plan_seq"),
        ]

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


def add_months(start, months):
    """Same day `months` later, clamped to the month's last day."""
    total = start.month - 1 + months
    year, month = start.year + total // 12, total % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


class Plan(models.Model):
    """Monthly record (count empty) or installments (count set, amount is the total)."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ledger_plans")
    kind = models.CharField(max_length=10, choices=Transaction.Kind.choices)
    title = models.CharField(max_length=120, blank=True)
    category = models.CharField(max_length=20)
    currency = models.CharField(max_length=3, default="TRY")
    amount_minor = models.BigIntegerField()
    count = models.PositiveSmallIntegerField(null=True, blank=True)
    start_date = models.DateField()
    done = models.PositiveSmallIntegerField(default=0)
    next_run = models.DateField()
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["active", "next_run"])]
        constraints = [models.CheckConstraint(condition=Q(amount_minor__gt=0), name="plan_amount_positive")]

    def __str__(self):
        return f"{self.title or self.category} {self.count or 'monthly'}"

    @property
    def finished(self):
        return self.count is not None and self.done >= self.count

    def share(self, index):
        """Amount of occurrence `index` (0-based); the first installment takes the remainder."""
        if self.count is None:
            return self.amount_minor
        base = self.amount_minor // self.count
        return self.amount_minor - base * (self.count - 1) if index == 0 else base


class Loan(models.Model):
    """Money lent to or borrowed from someone outside any group."""

    class Direction(models.TextChoices):
        LENT = "lent", "Borç verdim"
        BORROWED = "borrowed", "Borç aldım"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="loans")
    direction = models.CharField(max_length=10, choices=Direction.choices)
    person = models.CharField(max_length=80)
    amount_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="TRY")
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    settled_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["owner", "settled_on"])]
        constraints = [models.CheckConstraint(condition=Q(amount_minor__gt=0), name="loan_amount_positive")]

    def __str__(self):
        return f"{self.direction} {self.person} {self.amount_minor}"


class OpeningBalance(models.Model):
    """Money on hand at the start of `date`; wallet balance builds on it."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="opening_balances")
    currency = models.CharField(max_length=3, default="TRY")
    amount_minor = models.BigIntegerField()  # may be negative (overdraft)
    date = models.DateField(default=timezone.localdate)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "currency"], name="unique_opening_balance")]

    def __str__(self):
        return f"{self.currency} {self.amount_minor}"
