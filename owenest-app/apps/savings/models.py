from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

USER = settings.AUTH_USER_MODEL

# Priced automatically; stocks use any BIST code, funds and "other" are manual.
CATALOG = {
    "fx": {"USD": "ABD doları", "EUR": "Euro", "GBP": "Sterlin"},
    "gold": {
        "gram": "Gram altın",
        "ceyrek": "Çeyrek altın",
        "yarim": "Yarım altın",
        "tam": "Tam altın",
        "cumhuriyet": "Cumhuriyet altını",
    },
    "silver": {"gram": "Gram gümüş"},
}


class Asset(models.Model):
    class Kind(models.TextChoices):
        FX = "fx", "Döviz"
        GOLD = "gold", "Altın"
        SILVER = "silver", "Gümüş"
        STOCK = "stock", "Hisse"
        FUND = "fund", "Fon"
        OTHER = "other", "Diğer"

    owner = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="assets")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=80)
    manual_price = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True)
    manual_price_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["owner", "kind", "code"], name="unique_asset")]

    def __str__(self):
        return f"{self.kind}:{self.code}"


class Trade(models.Model):
    class Side(models.TextChoices):
        BUY = "buy", "Alış"
        SELL = "sell", "Satış"

    owner = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="trades")
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="trades")
    side = models.CharField(max_length=4, choices=Side.choices)
    quantity = models.DecimalField(max_digits=20, decimal_places=6)
    price = models.DecimalField(max_digits=18, decimal_places=6)  # TRY per unit
    fee_minor = models.BigIntegerField(default=0)
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["asset", "date"])]
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="trade_quantity_positive"),
            models.CheckConstraint(condition=Q(price__gt=0), name="trade_price_positive"),
            models.CheckConstraint(condition=Q(fee_minor__gte=0), name="trade_fee_not_negative"),
        ]

    def __str__(self):
        return f"{self.side} {self.quantity} {self.asset_id}"

    @property
    def gross_minor(self):
        return round(self.quantity * self.price * 100)

    @property
    def cash_minor(self):
        """Effect on the savings cash: negative for buys."""
        if self.side == self.Side.BUY:
            return -(self.gross_minor + self.fee_minor)
        return self.gross_minor - self.fee_minor


class CashMove(models.Model):
    """Money moved between the wallet and savings."""

    class Direction(models.TextChoices):
        IN = "in", "Birikime aktarıldı"
        OUT = "out", "Cüzdana aktarıldı"

    owner = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="cash_moves")
    direction = models.CharField(max_length=3, choices=Direction.choices)
    amount_minor = models.BigIntegerField()
    date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["owner", "date"])]
        constraints = [models.CheckConstraint(condition=Q(amount_minor__gt=0), name="cash_move_positive")]

    def __str__(self):
        return f"{self.direction} {self.amount_minor}"


class Goal(models.Model):
    owner = models.ForeignKey(USER, on_delete=models.CASCADE, related_name="saving_goals")
    title = models.CharField(max_length=80)
    target_minor = models.BigIntegerField()
    deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(target_minor__gt=0), name="goal_target_positive")]

    def __str__(self):
        return self.title


class Price(models.Model):
    """Latest delayed market price, shared by everyone."""

    kind = models.CharField(max_length=10)
    code = models.CharField(max_length=40)
    price = models.DecimalField(max_digits=18, decimal_places=6)
    change_pct = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    source = models.CharField(max_length=20)
    fetched_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["kind", "code"], name="unique_price")]

    def __str__(self):
        return f"{self.kind}:{self.code} {self.price}"
