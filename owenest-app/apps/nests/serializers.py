from rest_framework import serializers

from apps.accounts.serializers import MemberSerializer
from apps.expenses.money import from_minor

from .models import Membership, Nest

CURRENCIES = ["TRY", "EUR", "USD", "GBP"]


class NestSerializer(serializers.ModelSerializer):
    members = MemberSerializer(many=True, read_only=True)
    owner_id = serializers.SerializerMethodField()
    my_net = serializers.SerializerMethodField()
    currency = serializers.ChoiceField(choices=CURRENCIES, default="TRY")

    class Meta:
        model = Nest
        fields = [
            "id",
            "name",
            "kind",
            "currency",
            "invite_code",
            "members",
            "owner_id",
            "my_net",
            "is_archived",
            "created_at",
        ]
        read_only_fields = ["id", "invite_code", "members", "created_at"]

    def get_owner_id(self, nest) -> int | None:
        return next((m.user_id for m in nest.memberships.all() if m.role == Membership.Role.OWNER), None)

    def get_my_net(self, nest) -> str:
        return from_minor(self.context.get("nets", {}).get(nest.pk, 0))

    def validate_currency(self, value):
        if self.instance and value != self.instance.currency and self.instance.expenses.exists():
            raise serializers.ValidationError("Harcaması olan grubun para birimi değiştirilemez.")
        return value


class JoinSerializer(serializers.Serializer):
    invite_code = serializers.CharField(max_length=16)


class MemberActionSerializer(serializers.Serializer):
    user = serializers.IntegerField()
