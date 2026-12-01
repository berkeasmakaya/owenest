import re

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.expenses.money import to_minor
from apps.expenses.serializers import MinorAmountField, money_field
from apps.nests.serializers import CURRENCIES

from .models import EXPENSE_CATEGORIES, INCOME_CATEGORIES, Budget, Transaction
from .selectors import group_shares, month_overview

MONTH_RE = re.compile(r"(\d{4})-(0[1-9]|1[0-2])")
EXPENSE_KEYS = {k for k, _ in EXPENSE_CATEGORIES}
INCOME_KEYS = {k for k, _ in INCOME_CATEGORIES}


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

    class Meta:
        model = Transaction
        fields = ["id", "kind", "amount", "currency", "category", "date", "note", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        kind = attrs.get("kind") or self.instance.kind
        category = attrs.get("category") or (self.instance.category if self.instance else "")
        allowed = INCOME_KEYS if kind == Transaction.Kind.INCOME else EXPENSE_KEYS
        if category not in allowed:
            raise ValidationError({"category": ["Bu tür için geçerli bir kategori seç."]})
        attrs["category"] = category
        return attrs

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


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    lookup_value_converter = "int"

    def get_queryset(self):
        qs = Transaction.objects.filter(owner=self.request.user)
        if self.action == "list" and "month" in self.request.query_params:
            year, month = parse_month(self.request)
            qs = qs.filter(date__year=year, date__month=month)
        return qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class BudgetItem(serializers.Serializer):
    category = serializers.CharField(allow_blank=True, max_length=20)
    amount = money_field(required=False, allow_null=True)

    def validate_category(self, value):
        if value and value not in EXPENSE_KEYS:
            raise ValidationError("Geçersiz kategori.")
        return value


class BudgetSet(serializers.Serializer):
    currency = serializers.ChoiceField(choices=CURRENCIES)
    items = BudgetItem(many=True, max_length=len(EXPENSE_CATEGORIES) + 1)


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
    return Response(month_overview(request.user, year, month))


@extend_schema(responses={200: None})
@api_view(["GET"])
def shares(request):
    year, month = parse_month(request)
    return Response(group_shares(request.user, year, month))
