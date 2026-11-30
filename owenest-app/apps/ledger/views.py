import re

from django.db.models import Sum
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.expenses.balances import money

from .models import Transaction

MONTH_RE = re.compile(r"(\d{4})-(0[1-9]|1[0-2])")


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ["id", "kind", "amount", "category", "date", "note", "created_at"]
        read_only_fields = ["id", "created_at"]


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
        totals = dict(self.get_queryset().values_list("kind").annotate(s=Sum("amount")))
        income = totals.get("income") or 0
        expense = totals.get("expense") or 0
        return Response({"income": money(income), "expense": money(expense), "net": money(income - expense)})
