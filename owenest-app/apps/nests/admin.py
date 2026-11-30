from django.contrib import admin

from .models import Membership, Nest


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0


@admin.register(Nest)
class NestAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "currency", "is_archived", "created_at"]
    inlines = [MembershipInline]
