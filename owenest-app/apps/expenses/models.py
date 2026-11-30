from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from apps.nests.models import Nest

USER = settings.AUTH_USER_MODEL


class Expense(models.Model):
    class Category(models.TextChoices):
        RENT = "rent", "Kira"
        BILL = "bill", "Fatura"
        GROCERY = "grocery", "Market"
        FOOD = "food", "Yemek"
        TRANSPORT = "transport", "Ulaşım"
        HOME = "home", "Ev eşyası"
        FUN = "fun", "Eğlence"
        TRAVEL = "travel", "Seyahat"
        OTHER = "other", "Diğer"

    class Method(models.TextChoices):
        EQUAL = "equal", "Eşit"
        EXACT = "exact", "Tutar"
        PERCENT = "percent", "Yüzde"
        SHARES = "shares", "Pay"
        ITEMIZED = "itemized", "Kalem kalem"

    nest = models.ForeignKey(Nest, on_delete=models.CASCADE, related_name="expenses")
    title = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    amount_minor = models.BigIntegerField()
    split_method = models.CharField(max_length=10, choices=Method.choices, default=Method.EQUAL)
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=500, blank=True)
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["nest", "-date", "-created_at"])]
        constraints = [models.CheckConstraint(condition=Q(amount_minor__gt=0), name="expense_amount_positive")]

    def __str__(self):
        return self.title


class ExpensePayer(models.Model):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="payers")
    user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    amount_minor = models.BigIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["expense", "user"], name="unique_expense_payer"),
            models.CheckConstraint(condition=Q(amount_minor__gt=0), name="payer_amount_positive"),
        ]

    def __str__(self):
        return f"{self.user_id} paid {self.amount_minor}"


class ExpenseShare(models.Model):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="shares")
    user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    amount_minor = models.BigIntegerField()
    # Raw input for re-editing: percent, units or exact amount.
    input_value = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["expense", "user"], name="unique_expense_share"),
            models.CheckConstraint(condition=Q(amount_minor__gte=0), name="share_amount_non_negative"),
        ]

    def __str__(self):
        return f"{self.user_id} owes {self.amount_minor}"


class ExpenseItem(models.Model):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=120)
    amount_minor = models.BigIntegerField()
    position = models.PositiveSmallIntegerField(default=0)
    participants = models.ManyToManyField(USER, related_name="+")

    class Meta:
        ordering = ["position", "id"]
        constraints = [models.CheckConstraint(condition=Q(amount_minor__gt=0), name="item_amount_positive")]

    def __str__(self):
        return self.name


class Settlement(models.Model):
    nest = models.ForeignKey(Nest, on_delete=models.CASCADE, related_name="settlements")
    from_user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    to_user = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    amount_minor = models.BigIntegerField()
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["nest", "-date", "-created_at"])]
        constraints = [
            models.CheckConstraint(condition=Q(amount_minor__gt=0), name="settlement_amount_positive"),
            models.CheckConstraint(condition=~Q(from_user=F("to_user")), name="settlement_distinct_users"),
        ]

    def __str__(self):
        return f"{self.from_user_id} -> {self.to_user_id}: {self.amount_minor}"
