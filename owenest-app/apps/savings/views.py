import re
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, viewsets
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.expenses.money import from_minor, to_minor
from apps.expenses.serializers import MinorAmountField, money_field

from .models import CATALOG, Asset, CashMove, Goal, Price, Trade
from .portfolio import OversellError, cash_minor, replay, summary
from .prices import STOCK_CODE

MONTH_RE = re.compile(r"(\d{4})-(0[1-9]|1[0-2])")


def not_future(value):
    if value and value > timezone.localdate():
        raise ValidationError("İleri tarihli kayıt eklenemez.")
    return value


def check_books(user, asset=None):
    """Run inside the write's transaction; any error rolls it back."""
    if asset is not None:
        try:
            replay(asset.trades.all())
        except OversellError as exc:
            raise ValidationError({"quantity": [str(exc)]}) from exc
    if cash_minor(user) < 0:
        raise ValidationError({"cash": ["Birikimdeki nakit yetmiyor. Önce para ekle."]})


def decimal_field(**kw):
    return serializers.DecimalField(max_digits=20, decimal_places=6, min_value=Decimal("0.000001"), **kw)


class TradeSerializer(serializers.ModelSerializer):
    asset = serializers.PrimaryKeyRelatedField(queryset=Asset.objects.none(), required=False)
    kind = serializers.ChoiceField(choices=Asset.Kind.choices, write_only=True, required=False)
    code = serializers.CharField(max_length=40, write_only=True, required=False)
    name = serializers.CharField(max_length=80, write_only=True, required=False, allow_blank=True)
    quantity = decimal_field()
    price = decimal_field()
    fee = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal(0), required=False, write_only=True
    )
    date = serializers.DateField(required=False, validators=[not_future])
    fund_from_wallet = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Trade
        fields = [
            "id", "asset", "kind", "code", "name", "side", "quantity", "price", "fee",
            "date", "note", "fund_from_wallet", "created_at",
        ]  # fmt: skip
        read_only_fields = ["id", "created_at"]

    def get_fields(self):
        fields = super().get_fields()
        fields["asset"].queryset = Asset.objects.filter(owner=self.context["request"].user)
        return fields

    def validate(self, attrs):
        if self.instance is None and "asset" not in attrs:
            attrs["asset"] = self._asset_from(attrs)
        for key in ("kind", "code", "name"):
            attrs.pop(key, None)
        return attrs

    def _asset_from(self, attrs):
        kind, code, name = attrs.get("kind"), (attrs.get("code") or "").strip(), (attrs.get("name") or "").strip()
        if not kind:
            raise ValidationError({"asset": ["Varlık seç."]})
        if kind in CATALOG:
            if code not in CATALOG[kind]:
                raise ValidationError({"code": ["Geçersiz seçim."]})
            name = CATALOG[kind][code]
        elif kind == Asset.Kind.STOCK:
            code = code.upper().removesuffix(".IS")
            if not STOCK_CODE.fullmatch(code):
                raise ValidationError({"code": ["Hisse kodunu yaz, örn. THYAO."]})
            name = name or code
        else:
            name = name or code
            if not name:
                raise ValidationError({"name": ["Bir isim yaz."]})
            code = code.upper() if kind == Asset.Kind.FUND and code else slugify(name)[:40] or name[:40]
        user = self.context["request"].user
        asset, created = Asset.objects.get_or_create(owner=user, kind=kind, code=code, defaults={"name": name})
        if created and kind == Asset.Kind.STOCK:
            from .tasks import refresh_one_stock

            transaction.on_commit(lambda: refresh_one_stock.delay(code))
        return asset

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["fee"] = MinorAmountField().to_representation(instance.fee_minor)
        data["total"] = from_minor(abs(instance.cash_minor))
        return data

    def save_with(self, **extra):
        fund = self.validated_data.pop("fund_from_wallet", False)
        if "fee" in self.validated_data:
            self.validated_data["fee_minor"] = to_minor(self.validated_data.pop("fee"))
        user = self.context["request"].user
        with transaction.atomic():
            trade = self.save(**extra)
            if fund and trade.side == Trade.Side.BUY and (short := -cash_minor(user)) > 0:
                CashMove.objects.create(
                    owner=user, direction=CashMove.Direction.IN, amount_minor=short, date=trade.date, note="Alım için"
                )
            check_books(user, trade.asset)
        return trade


class TradeViewSet(viewsets.ModelViewSet):
    serializer_class = TradeSerializer
    lookup_value_converter = "int"
    pagination_class = None

    def get_queryset(self):
        qs = Trade.objects.filter(owner=self.request.user).select_related("asset").order_by("-date", "-pk")
        if (asset := self.request.query_params.get("asset", "")).isdigit():
            qs = qs.filter(asset_id=int(asset))
        return qs

    def perform_create(self, serializer):
        serializer.save_with(owner=self.request.user)

    def perform_update(self, serializer):
        serializer.save_with()

    def perform_destroy(self, instance):
        with transaction.atomic():
            asset = instance.asset
            instance.delete()
            check_books(self.request.user, asset)


class AssetSerializer(serializers.ModelSerializer):
    manual_price = decimal_field(required=False, allow_null=True)

    class Meta:
        model = Asset
        fields = ["id", "kind", "code", "name", "manual_price", "manual_price_at"]
        read_only_fields = ["id", "kind", "code", "manual_price_at"]

    def update(self, instance, validated):
        if "manual_price" in validated:
            validated["manual_price_at"] = timezone.now() if validated["manual_price"] else None
        return super().update(instance, validated)


class AssetViewSet(viewsets.ModelViewSet):
    serializer_class = AssetSerializer
    lookup_value_converter = "int"
    pagination_class = None
    http_method_names = ["get", "patch", "delete"]

    def get_queryset(self):
        return Asset.objects.filter(owner=self.request.user)

    def perform_destroy(self, instance):
        with transaction.atomic():
            instance.delete()
            check_books(self.request.user)


class CashMoveSerializer(serializers.ModelSerializer):
    amount = money_field(write_only=True)
    date = serializers.DateField(required=False, validators=[not_future])

    class Meta:
        model = CashMove
        fields = ["id", "direction", "amount", "date", "note", "created_at"]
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


class CashMoveViewSet(viewsets.ModelViewSet):
    serializer_class = CashMoveSerializer
    lookup_value_converter = "int"
    pagination_class = None

    def get_queryset(self):
        qs = CashMove.objects.filter(owner=self.request.user).order_by("-date", "-pk")
        if self.action == "list":
            if match := MONTH_RE.fullmatch(self.request.query_params.get("month", "")):
                return qs.filter(date__year=int(match[1]), date__month=int(match[2]))
            return qs[:100]
        return qs

    def _guarded(self, fn):
        with transaction.atomic():
            fn()
            check_books(self.request.user)

    def perform_create(self, serializer):
        self._guarded(lambda: serializer.save(owner=self.request.user))

    def perform_update(self, serializer):
        self._guarded(serializer.save)

    def perform_destroy(self, instance):
        self._guarded(instance.delete)


class GoalSerializer(serializers.ModelSerializer):
    target = money_field(write_only=True)
    title = serializers.CharField(max_length=80, trim_whitespace=True)

    class Meta:
        model = Goal
        fields = ["id", "title", "target", "deadline", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_deadline(self, value):
        if value and value < timezone.localdate():
            raise ValidationError("Geçmiş bir tarih seçilemez.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["target"] = MinorAmountField().to_representation(instance.target_minor)
        return data

    def _with_minor(self, validated):
        if "target" in validated:
            validated["target_minor"] = to_minor(validated.pop("target"))
        return validated

    def create(self, validated_data):
        return super().create(self._with_minor(validated_data))

    def update(self, instance, validated_data):
        return super().update(instance, self._with_minor(validated_data))


class GoalViewSet(viewsets.ModelViewSet):
    serializer_class = GoalSerializer
    lookup_value_converter = "int"
    pagination_class = None

    def get_queryset(self):
        return Goal.objects.filter(owner=self.request.user).order_by("deadline", "pk")

    def perform_create(self, serializer):
        if Goal.objects.filter(owner=self.request.user).count() >= 20:
            raise ValidationError({"title": ["En fazla 20 hedef ekleyebilirsin."]})
        serializer.save(owner=self.request.user)


@extend_schema(responses={200: None})
@api_view(["GET"])
def overview(request):
    return Response(summary(request.user))


@extend_schema(responses={200: None})
@api_view(["GET"])
def prices(request):
    """Latest catalog prices, to prefill a new buy."""
    rows = Price.objects.filter(kind__in=CATALOG)
    if code := request.query_params.get("stock", "").upper():
        rows = rows | Price.objects.filter(kind=Asset.Kind.STOCK, code=code)
    return Response({f"{p.kind}:{p.code}": {"price": f"{p.price:.4f}", "at": p.fetched_at.isoformat()} for p in rows})
