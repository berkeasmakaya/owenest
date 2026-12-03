from decimal import Decimal

from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers import MemberSerializer

from .models import Expense, Settlement
from .money import from_minor


def money_field(**kwargs):
    return serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"), **kwargs)


@extend_schema_field(OpenApiTypes.STR)
class MinorAmountField(serializers.Field):
    def to_representation(self, value):
        return from_minor(value)


# --- input ---


class PayerInput(serializers.Serializer):
    user = serializers.IntegerField()
    amount = money_field(required=False)


class EntryInput(serializers.Serializer):
    user = serializers.IntegerField()
    value = serializers.DecimalField(max_digits=14, decimal_places=4, min_value=Decimal("0"))


class ItemInput(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    amount = money_field()
    participants = serializers.ListField(child=serializers.IntegerField(), min_length=1, max_length=100)


class SplitInput(serializers.Serializer):
    method = serializers.ChoiceField(choices=Expense.Method.choices)
    participants = serializers.ListField(child=serializers.IntegerField(), required=False, max_length=100)
    entries = EntryInput(many=True, required=False, max_length=100)
    items = ItemInput(many=True, required=False, max_length=200)

    def validate(self, attrs):
        required = {"equal": "participants", "itemized": "items"}.get(attrs["method"], "entries")
        if not attrs.get(required):
            raise serializers.ValidationError({required: ["Bu bölüştürme yöntemi için gerekli."]})
        return attrs


def not_future(value):
    if value and value > timezone.localdate():
        raise serializers.ValidationError("İleri tarihli kayıt eklenemez.")
    return value


class ExpenseInput(serializers.Serializer):
    title = serializers.CharField(max_length=120)
    category = serializers.ChoiceField(choices=Expense.Category.choices, default=Expense.Category.OTHER)
    date = serializers.DateField(required=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    amount = money_field(required=False)
    payers = PayerInput(many=True, min_length=1, max_length=50)
    split = SplitInput()
    version = serializers.IntegerField(required=False, min_value=1)

    def validate_date(self, value):
        # Recurring runs pass their own "today".
        if value > self.context.get("today", timezone.localdate()):
            raise serializers.ValidationError("İleri tarihli kayıt eklenemez.")
        return value

    def validate(self, attrs):
        if attrs["split"]["method"] != Expense.Method.ITEMIZED and "amount" not in attrs:
            raise serializers.ValidationError({"amount": ["Tutar gerekli."]})
        return attrs


class SettlementInput(serializers.Serializer):
    from_user = serializers.IntegerField()
    to_user = serializers.IntegerField()
    amount = money_field()
    date = serializers.DateField(required=False, validators=[not_future])
    note = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")


# --- output ---


class PartSerializer(serializers.Serializer):
    user = MemberSerializer()
    amount = MinorAmountField(source="amount_minor")


class ShareSerializer(PartSerializer):
    value = serializers.DecimalField(source="input_value", max_digits=14, decimal_places=4, allow_null=True)


class ItemSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    amount = MinorAmountField(source="amount_minor")
    participants = serializers.SerializerMethodField()

    def get_participants(self, item) -> list[int]:
        return [u.pk for u in item.participants.all()]


class ExpenseSerializer(serializers.ModelSerializer):
    amount = MinorAmountField(source="amount_minor")
    payers = PartSerializer(many=True)
    shares = ShareSerializer(many=True)
    items = ItemSerializer(many=True)
    created_by = MemberSerializer()
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = [
            "id",
            "title",
            "category",
            "amount",
            "split_method",
            "date",
            "note",
            "payers",
            "shares",
            "items",
            "created_by",
            "can_edit",
            "version",
            "created_at",
            "updated_at",
        ]

    def get_can_edit(self, expense) -> bool:
        ctx = self.context
        return ctx.get("is_owner", False) or expense.created_by_id == ctx["request"].user.pk


class SettlementSerializer(serializers.ModelSerializer):
    amount = MinorAmountField(source="amount_minor")
    from_user = MemberSerializer()
    to_user = MemberSerializer()
    created_by = MemberSerializer()

    class Meta:
        model = Settlement
        fields = ["id", "from_user", "to_user", "amount", "date", "note", "created_by", "created_at"]
