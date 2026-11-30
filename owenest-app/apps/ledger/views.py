import re

from django.db.models import Sum
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.expenses.money import from_minor, to_minor
from apps.expenses.serializers import MinorAmountField, money_field
from apps.nests.serializers import CURRENCIES

from .models import Transaction

MONTH_RE = re.compile(r"(\d{4})-(0[1-9]|1[0-2])")


class TransactionSerializer(serializers.ModelSerializer):
    amount = money_field(write_only=True)
    currency = serializers.ChoiceField(choices=CURRENCIES, default="TRY")

    class Meta:
        model = Transaction
        fields = ["id", "kind", "amount", "currency", "category", "date", "note", "created_at"]
        read_only_fields = ["id", "created_at"]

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
        month = self.request.query_params.get("month", "")
        if month:
            match = MONTH_RE.fullmatch(month)
            if not match:
                raise ValidationError({"month": ["Ay YYYY-AA biçiminde olmalı."]})
            qs = qs.filter(date__year=int(match[1]), date__month=int(match[2]))
        return qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=False)
    def summary(self, request):
        rows = self.get_queryset().values_list("currency", "kind").annotate(total=Sum("amount_minor")).order_by()
        totals = {}
        for currency, kind, total in rows:
            totals.setdefault(currency, {"income": 0, "expense": 0})[kind] = total
        return Response(
            [
                {
                    "currency": currency,
                    "income": from_minor(t["income"]),
                    "expense": from_minor(t["expense"]),
                    "net": from_minor(t["income"] - t["expense"]),
                }
                for currency, t in sorted(totals.items())
            ]
        )
