from django.contrib import admin

from apps.core.admin import ReadOnlyAdmin

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(ReadOnlyAdmin):
    list_display = ["owner", "kind", "amount_minor", "currency", "date"]
