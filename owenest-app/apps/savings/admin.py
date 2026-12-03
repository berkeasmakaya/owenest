from django.contrib import admin

from apps.core.admin import ReadOnlyAdmin

from .models import Asset, CashMove, Goal, Price, Trade


@admin.register(Asset)
class AssetAdmin(ReadOnlyAdmin):
    list_display = ["owner", "kind", "code", "name"]


@admin.register(Trade)
class TradeAdmin(ReadOnlyAdmin):
    list_display = ["owner", "asset", "side", "quantity", "price", "date"]


@admin.register(CashMove)
class CashMoveAdmin(ReadOnlyAdmin):
    list_display = ["owner", "direction", "amount_minor", "date"]


@admin.register(Goal)
class GoalAdmin(ReadOnlyAdmin):
    list_display = ["owner", "title", "target_minor", "deadline"]


@admin.register(Price)
class PriceAdmin(ReadOnlyAdmin):
    list_display = ["kind", "code", "price", "source", "fetched_at"]
