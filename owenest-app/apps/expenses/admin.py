from django.contrib import admin

from .models import Expense, ExpenseShare, Settlement


class ShareInline(admin.TabularInline):
    model = ExpenseShare
    extra = 0


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["title", "nest", "amount", "paid_by", "date"]
    list_filter = ["nest", "category"]
    inlines = [ShareInline]


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = ["nest", "from_user", "to_user", "amount", "date"]
