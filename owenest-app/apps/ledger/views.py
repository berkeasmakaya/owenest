import re
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from apps.expenses.money import from_minor, to_minor
from apps.expenses.serializers import MinorAmountField, money_field
from apps.nests.models import Nest
from apps.nests.serializers import CURRENCIES

from .cards import card_debts, card_history, closing_for, due_for
from .cash import balances_on, month_bounds, month_movements, wallet_summary
from .debts import open_debts
from .models import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    SAVINGS_BUDGET,
    Budget,
    Card,
    CardPayment,
    Loan,
    OpeningBalance,
    Plan,
    Transaction,
    add_months,
)
from .selectors import group_shares, month_overview
from .services import run_due_for, run_plan

MONTH_RE = re.compile(r"(\d{4})-(0[1-9]|1[0-2])")
EXPENSE_KEYS = {k for k, _ in EXPENSE_CATEGORIES}
INCOME_KEYS = {k for k, _ in INCOME_CATEGORIES}


def check_category(kind, category):
    allowed = INCOME_KEYS if kind == Transaction.Kind.INCOME else EXPENSE_KEYS
    if category not in allowed:
        raise ValidationError({"category": ["Bu tür için geçerli bir kategori seç."]})


def check_card(attrs, instance, user):
    """Card must be mine, match the currency and only pay expenses."""
    card = attrs.get("card", instance.card if instance else None)
    if card is None:
        return
    kind = attrs.get("kind") or instance.kind
    currency = attrs.get("currency") or (instance.currency if instance else "TRY")
    if card.owner_id != user.pk:
        raise ValidationError({"card": ["Kart bulunamadı."]})
    if kind != Transaction.Kind.EXPENSE:
        raise ValidationError({"card": ["Kartla sadece gider eklenir."]})
    if card.currency != currency:
        raise ValidationError({"card": [f"Bu kart {card.currency} ile çalışıyor."]})


def parse_month(request):
    raw = request.query_params.get("month", "")
    if not raw:
        today = timezone.localdate()
        return today.year, today.month
    match = MONTH_RE.fullmatch(raw)
    if not match:
        raise ValidationError({"month": ["Ay YYYY-AA biçiminde olmalı."]})
    return int(match[1]), int(match[2])


class TransactionSerializer(serializers.ModelSerializer):
    amount = money_field(write_only=True)
    currency = serializers.ChoiceField(choices=CURRENCIES, default="TRY")
    card = serializers.PrimaryKeyRelatedField(queryset=Card.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Transaction
        fields = ["id", "kind", "amount", "currency", "category", "title", "date", "note", "plan", "card", "created_at"]
        read_only_fields = ["id", "plan", "created_at"]

    def validate_date(self, value):
        if value > timezone.localdate():
            raise ValidationError("İleri tarihli kayıt eklenemez.")
        return value

    def validate(self, attrs):
        kind = attrs.get("kind") or self.instance.kind
        category = attrs.get("category") or (self.instance.category if self.instance else "")
        check_category(kind, category)
        attrs["category"] = category
        check_card(attrs, self.instance, self.context["request"].user)
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["amount"] = MinorAmountField().to_representation(instance.amount_minor)
        plan = instance.plan
        data["repeat"] = None
        if plan is not None:
            data["repeat"] = {"seq": instance.seq, "count": plan.count}
        return data

    def _with_minor(self, validated):
        if "amount" in validated:
            validated["amount_minor"] = to_minor(validated.pop("amount"))
        return validated

    def create(self, validated_data):
        return super().create(self._with_minor(validated_data))

    def update(self, instance, validated_data):
        return super().update(instance, self._with_minor(validated_data))


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    lookup_value_converter = "int"

    def get_queryset(self):
        qs = Transaction.objects.filter(owner=self.request.user).select_related("plan")
        if self.action == "list":
            run_due_for(self.request.user)
        if self.action == "list" and "month" in self.request.query_params:
            year, month = parse_month(self.request)
            qs = qs.filter(date__year=year, date__month=month)
        return qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class PlanSerializer(serializers.ModelSerializer):
    amount = money_field(write_only=True)
    currency = serializers.ChoiceField(choices=CURRENCIES, default="TRY")
    count = serializers.IntegerField(min_value=2, max_value=60, required=False, allow_null=True)
    card = serializers.PrimaryKeyRelatedField(queryset=Card.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Plan
        fields = [
            "id", "kind", "title", "category", "amount", "currency", "count", "card",
            "start_date", "done", "next_run", "active", "created_at",
        ]  # fmt: skip
        read_only_fields = ["id", "done", "next_run", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:  # only pause/resume after creation
            for name, field in fields.items():
                if name != "active":
                    field.read_only = True
        return fields

    def validate_start_date(self, value):
        if value > timezone.localdate() + timedelta(days=366):
            raise ValidationError("Başlangıç en fazla bir yıl sonra olabilir.")
        if value < timezone.localdate() - timedelta(days=366 * 5):
            raise ValidationError("Başlangıç çok eski.")
        return value

    def validate(self, attrs):
        if self.instance is None:
            check_category(attrs["kind"], attrs["category"])
            if attrs.get("count") and attrs["kind"] != Transaction.Kind.EXPENSE:
                raise ValidationError({"count": ["Taksit yalnızca giderde olur."]})
            check_card(attrs, None, self.context["request"].user)
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["amount"] = MinorAmountField().to_representation(instance.amount_minor)
        data["monthly"] = MinorAmountField().to_representation(instance.share(min(instance.done, 1)))
        return data

    def create(self, validated):
        validated["amount_minor"] = to_minor(validated.pop("amount"))
        validated["next_run"] = validated["start_date"]
        return super().create(validated)

    def update(self, instance, validated):
        resumed = validated.get("active") and not instance.active
        if resumed and instance.finished:
            raise ValidationError({"active": ["Tüm taksitler tamamlandı."]})
        if resumed and instance.count is None:
            # Skip the months missed while paused.
            today = timezone.localdate()
            while instance.next_run < today:
                instance.done += 1
                instance.next_run = add_months(instance.start_date, instance.done)
        return super().update(instance, validated)


class PlanViewSet(viewsets.ModelViewSet):
    serializer_class = PlanSerializer
    lookup_value_converter = "int"
    http_method_names = ["get", "post", "patch", "delete"]
    pagination_class = None

    def get_queryset(self):
        return Plan.objects.filter(owner=self.request.user).order_by("-active", "-created_at")

    def perform_create(self, serializer):
        plan = serializer.save(owner=self.request.user)
        run_plan(plan.pk)

    def perform_update(self, serializer):
        plan = serializer.save()
        run_plan(plan.pk)


class LoanSerializer(serializers.ModelSerializer):
    amount = money_field(write_only=True)
    currency = serializers.ChoiceField(choices=CURRENCIES, default="TRY")
    person = serializers.CharField(max_length=80, trim_whitespace=True)

    class Meta:
        model = Loan
        fields = ["id", "direction", "person", "amount", "currency", "date", "note", "settled_on", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_date(self, value):
        if value > timezone.localdate():
            raise ValidationError("İleri tarihli kayıt eklenemez.")
        return value

    def validate_settled_on(self, value):
        if value and value > timezone.localdate():
            raise ValidationError("İleri tarih seçilemez.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["amount"] = MinorAmountField().to_representation(instance.amount_minor)
        return data

    def _with_minor(self, validated):
        if "amount" in validated:
            validated["amount_minor"] = to_minor(validated.pop("amount"))
        return validated

    def create(self, validated_data):
        return super().create(self._with_minor(validated_data))

    def update(self, instance, validated_data):
        return super().update(instance, self._with_minor(validated_data))


class LoanViewSet(viewsets.ModelViewSet):
    serializer_class = LoanSerializer
    lookup_value_converter = "int"
    pagination_class = None

    def get_queryset(self):
        qs = Loan.objects.filter(owner=self.request.user).order_by("-date", "-pk")
        if self.action == "list":
            qs = qs.filter(settled_on__isnull=False)[:50]  # open ones come from /debts/
        return qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


@extend_schema(responses={200: None})
@api_view(["GET"])
def debts(request):
    raw = request.query_params.get("nest")
    nest_id = int(raw) if raw and raw.isdigit() else None
    return Response(open_debts(request.user, nest_id))


class BudgetItem(serializers.Serializer):
    category = serializers.CharField(allow_blank=True, max_length=20)
    amount = money_field(required=False, allow_null=True)

    def validate_category(self, value):
        if value and value not in EXPENSE_KEYS and value != SAVINGS_BUDGET:
            raise ValidationError("Geçersiz kategori.")
        return value


class BudgetSet(serializers.Serializer):
    currency = serializers.ChoiceField(choices=CURRENCIES)
    items = BudgetItem(many=True, max_length=len(EXPENSE_CATEGORIES) + 2)


@extend_schema(request=BudgetSet, responses={204: None})
@api_view(["PUT"])
def set_budgets(request):
    """Replace all budgets for one currency; empty amount removes it."""
    data = BudgetSet(data=request.data)
    data.is_valid(raise_exception=True)
    currency = data.validated_data["currency"]
    items = {i["category"]: i.get("amount") for i in data.validated_data["items"]}
    with transaction.atomic():
        Budget.objects.filter(owner=request.user, currency=currency).delete()
        Budget.objects.bulk_create(
            Budget(owner=request.user, currency=currency, category=cat, amount_minor=to_minor(amount))
            for cat, amount in items.items()
            if amount
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(responses={200: None})
@api_view(["GET"])
def overview(request):
    year, month = parse_month(request)
    run_due_for(request.user)  # backstop if the daily task missed
    return Response(month_overview(request.user, year, month))


@extend_schema(responses={200: None})
@api_view(["GET"])
def shares(request):
    year, month = parse_month(request)
    return Response(group_shares(request.user, year, month))


def _movement(row):
    out = {k: v for k, v in row.items() if k != "tx"}
    out["amount"] = from_minor(row["amount"])
    for key in ("date", "loan_date", "settled_on", "closing", "due", "card_due"):
        if out.get(key):
            out[key] = out[key].isoformat()
    if "tx" in row:
        out["tx"] = TransactionSerializer(row["tx"]).data
    return out


@extend_schema(responses={200: None})
@api_view(["GET"])
def month(request):
    """Everything the wallet's month screen needs, in one round trip."""
    year, mon = parse_month(request)
    today = timezone.localdate()
    run_due_for(request.user)
    data = month_overview(request.user, year, mon)
    rows, totals = month_movements(request.user, year, mon, today)
    balances, openings = balances_on(request.user, min(month_bounds(year, mon)[1], today))
    known = {c["currency"] for c in data["currencies"]}
    for currency in totals:
        if currency not in known:
            data["currencies"].append(month_overview_blank(currency))
    for c in data["currencies"]:
        t = totals.get(c["currency"], {"in": 0, "out": 0})
        c["cash_in"] = from_minor(t["in"])
        c["cash_out"] = from_minor(t["out"])
        c["cash_net"] = from_minor(t["in"] - t["out"])
        c["balance"] = from_minor(balances.get(c["currency"], 0))
        c["has_opening"] = c["currency"] in openings
    data["movements"] = [_movement(r) for r in rows]
    data["debts"] = open_debts(request.user)
    data["cards"] = card_debts(request.user, today)
    return Response(data)


def month_overview_blank(currency):
    zero = from_minor(0)
    return {
        "currency": currency, "income": zero, "own_expense": zero, "group_expense": zero, "expense": zero,
        "net": zero, "budget": None, "categories": [], "cumulative": [],
    }  # fmt: skip


@extend_schema(responses={200: None})
@api_view(["GET"])
def wallet(request):
    currency = request.query_params.get("currency", "TRY")
    if currency not in CURRENCIES:
        raise ValidationError({"currency": ["Geçersiz para birimi."]})
    data = wallet_summary(request.user, currency, timezone.localdate())
    data["debts"] = open_debts(request.user)["totals"].get(currency, {"credit": "0.00", "debt": "0.00"})
    cards = card_debts(request.user, timezone.localdate())
    data["cards"] = [c for c in cards["cards"] if c["currency"] == currency]
    data["card_debt"] = cards["totals"].get(currency, "0.00")
    used = set(Transaction.objects.filter(owner=request.user).values_list("currency", flat=True).distinct())
    used |= set(Nest.objects.filter(memberships__user=request.user).values_list("currency", flat=True).distinct())
    used |= set(Loan.objects.filter(owner=request.user).values_list("currency", flat=True).distinct())
    data["currencies"] = sorted(used | {"TRY", currency}, key=lambda c: (c != "TRY", c))
    return Response(data)


class OpeningInput(serializers.Serializer):
    currency = serializers.ChoiceField(choices=CURRENCIES)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, allow_null=True)
    date = serializers.DateField(required=False)

    def validate_date(self, value):
        if value > timezone.localdate():
            raise ValidationError("İleri tarih seçilemez.")
        return value


@extend_schema(request=OpeningInput, responses={204: None})
@api_view(["PUT"])
def opening(request):
    """Set the starting balance for one currency; empty amount removes it."""
    data = OpeningInput(data=request.data)
    data.is_valid(raise_exception=True)
    v = data.validated_data
    if v.get("amount") is None:
        OpeningBalance.objects.filter(owner=request.user, currency=v["currency"]).delete()
    else:
        OpeningBalance.objects.update_or_create(
            owner=request.user,
            currency=v["currency"],
            defaults={"amount_minor": to_minor(v["amount"]), "date": v.get("date") or timezone.localdate()},
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


class CardSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=40, trim_whitespace=True)
    currency = serializers.ChoiceField(choices=CURRENCIES, default="TRY")
    statement_day = serializers.IntegerField(min_value=1, max_value=31)
    due_day = serializers.IntegerField(min_value=1, max_value=31)

    class Meta:
        model = Card
        fields = ["id", "name", "currency", "statement_day", "due_day"]

    def validate_currency(self, value):
        if self.instance and value != self.instance.currency and self.instance.transactions.exists():
            raise ValidationError("Harcaması olan kartın para birimi değişmez.")
        return value

    def validate(self, attrs):
        if attrs.get("statement_day", 0) == attrs.get("due_day", -1):
            raise ValidationError({"due_day": ["Son ödeme günü kesim gününden farklı olmalı."]})
        return attrs


class CardViewSet(viewsets.ModelViewSet):
    serializer_class = CardSerializer
    lookup_value_converter = "int"
    pagination_class = None
    http_method_names = ["get", "post", "put", "delete"]

    def get_queryset(self):
        return Card.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        if Card.objects.filter(owner=self.request.user).count() >= 10:
            raise ValidationError({"detail": "En fazla 10 kart eklenebilir."})
        serializer.save(owner=self.request.user)


class PaidInput(serializers.Serializer):
    closing = serializers.DateField()
    paid_on = serializers.DateField(required=False, allow_null=True)


@extend_schema(request=PaidInput, responses={204: None})
@api_view(["PUT"])
def card_paid(request, pk):
    """Set the day a statement was paid; empty means the due day."""
    card = Card.objects.filter(owner=request.user, pk=pk).first()
    if card is None:
        raise ValidationError({"detail": "Kart bulunamadı."})
    data = PaidInput(data=request.data)
    data.is_valid(raise_exception=True)
    closing, paid_on = data.validated_data["closing"], data.validated_data.get("paid_on")
    if closing_for(card, closing) != closing:
        raise ValidationError({"closing": ["Geçersiz ekstre tarihi."]})
    if paid_on is None:
        CardPayment.objects.filter(card=card, closing=closing).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    if paid_on < closing:
        raise ValidationError({"paid_on": ["Ödeme, hesap kesiminden önce olamaz."]})
    if paid_on > timezone.localdate():
        raise ValidationError({"paid_on": ["İleri tarih seçilemez."]})
    CardPayment.objects.update_or_create(card=card, closing=closing, defaults={"paid_on": paid_on})
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(responses={200: None})
@api_view(["GET"])
def card_detail(request, pk):
    """One card with its statements and the purchases on each."""
    card = Card.objects.filter(owner=request.user, pk=pk).first()
    if card is None:
        raise NotFound()
    today = timezone.localdate()
    history = card_history(card, today)
    for st in history:
        st["items"] = [_card_item(card, t) for t in st["items"]]
    debt = sum(to_minor(st["amount"]) for st in history if not st["paid"])
    return Response({**CardSerializer(card).data, "debt": from_minor(debt), "statements": history})


def _card_item(card, t):
    return _movement({
        "type": "tx", "key": f"t{t.pk}", "id": t.pk, "date": t.date, "currency": t.currency, "amount": -t.amount_minor,
        "tx": t, "cash": False, "card_name": card.name, "card_due": due_for(card, closing_for(card, t.date)),
    })  # fmt: skip
