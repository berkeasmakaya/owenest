from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import MemberSerializer

from .balances import split_equally
from .models import Expense, ExpenseShare, Settlement


class ShareSerializer(serializers.ModelSerializer):
    user = MemberSerializer(read_only=True)

    class Meta:
        model = ExpenseShare
        fields = ["user", "amount"]


class ShareInputSerializer(serializers.Serializer):
    user = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))


class ExpenseSerializer(serializers.ModelSerializer):
    paid_by = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    shares = ShareSerializer(many=True, read_only=True)
    # Equal split or explicit amounts.
    split_between = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)
    custom_shares = ShareInputSerializer(many=True, write_only=True, required=False)

    class Meta:
        model = Expense
        fields = [
            "id",
            "title",
            "amount",
            "category",
            "paid_by",
            "date",
            "note",
            "shares",
            "split_between",
            "custom_shares",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Tutar sıfırdan büyük olmalı.")
        return value

    def validate(self, attrs):
        nest = self.context["nest"]
        member_ids = set(nest.members.values_list("id", flat=True))
        paid_by = attrs.get("paid_by") or self.instance.paid_by
        if paid_by.id not in member_ids:
            raise serializers.ValidationError({"paid_by": "Ödeyen kişi bu grubun üyesi değil."})

        custom = attrs.pop("custom_shares", None)
        between = attrs.pop("split_between", None)
        if self.instance and not (custom or between or "amount" in attrs):
            attrs["_shares"] = None  # partial edit: keep existing shares
            return attrs
        attrs.setdefault("amount", getattr(self.instance, "amount", None))
        between = between or sorted(member_ids)
        if custom:
            shares = {s["user"]: s["amount"] for s in custom}
            if sum(shares.values()) != attrs["amount"]:
                raise serializers.ValidationError({"custom_shares": "Paylar toplamı tutara eşit olmalı."})
        else:
            shares = split_equally(attrs["amount"], list(dict.fromkeys(between)))
        if not set(shares) <= member_ids:
            raise serializers.ValidationError("Paylaşımdaki herkes grubun üyesi olmalı.")
        attrs["_shares"] = shares
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        shares = validated_data.pop("_shares")
        expense = Expense.objects.create(**validated_data)
        ExpenseShare.objects.bulk_create(
            ExpenseShare(expense=expense, user_id=uid, amount=amt) for uid, amt in shares.items()
        )
        return expense

    @transaction.atomic
    def update(self, instance, validated_data):
        shares = validated_data.pop("_shares")
        instance = super().update(instance, validated_data)
        if shares is None:
            return instance
        instance.shares.all().delete()
        ExpenseShare.objects.bulk_create(
            ExpenseShare(expense=instance, user_id=uid, amount=amt) for uid, amt in shares.items()
        )
        return instance


class SettlementSerializer(serializers.ModelSerializer):
    from_user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    to_user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())

    class Meta:
        model = Settlement
        fields = ["id", "from_user", "to_user", "amount", "date", "note", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Tutar sıfırdan büyük olmalı.")
        return value

    def validate(self, attrs):
        member_ids = set(self.context["nest"].members.values_list("id", flat=True))
        if {attrs["from_user"].id, attrs["to_user"].id} - member_ids:
            raise serializers.ValidationError("İki taraf da grubun üyesi olmalı.")
        if attrs["from_user"] == attrs["to_user"]:
            raise serializers.ValidationError("Kişi kendine ödeme yapamaz.")
        if self.context["request"].user not in (attrs["from_user"], attrs["to_user"]):
            raise serializers.ValidationError("Ödemeyi sadece ödeyen ya da alan kişi kaydedebilir.")
        return attrs
