from django.contrib import admin

from apps.core.admin import ReadOnlyAdmin

from .models import Expense, ExpenseItem, ExpensePayer, ExpenseShare, Settlement


class PayerInline(admin.TabularInline):
    model = ExpensePayer
    extra = 0
    can_delete = False


class ShareInline(admin.TabularInline):
    model = ExpenseShare
    extra = 0
    can_delete = False


class ItemInline(admin.TabularInline):
    model = ExpenseItem
    extra = 0
    can_delete = False


@admin.register(Expense)
class ExpenseAdmin(ReadOnlyAdmin):
    list_display = ["title", "nest", "amount_minor", "split_method", "date"]
    list_filter = ["split_method", "category"]
    inlines = [PayerInline, ShareInline, ItemInline]


@admin.register(Settlement)
class SettlementAdmin(ReadOnlyAdmin):
    list_display = ["nest", "from_user", "to_user", "amount_minor", "date"]
