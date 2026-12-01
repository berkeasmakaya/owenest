from django.contrib import admin

from .models import RecurringExpense


@admin.register(RecurringExpense)
class RecurringAdmin(admin.ModelAdmin):
    list_display = ["title", "nest", "day_of_month", "next_run", "active"]
    readonly_fields = ["template", "last_error"]
