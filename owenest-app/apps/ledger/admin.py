from django.contrib import admin

from apps.core.admin import ReadOnlyAdmin

from .models import Plan, Transaction


@admin.register(Transaction)
class TransactionAdmin(ReadOnlyAdmin):
    list_display = ["owner", "kind", "amount_minor", "currency", "date"]


@admin.register(Plan)
class PlanAdmin(ReadOnlyAdmin):
    list_display = ["owner", "kind", "amount_minor", "count", "done", "next_run", "active"]
