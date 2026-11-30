from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class OweNestUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("OweNest", {"fields": ("display_name", "iban", "iban_holder")}),)
