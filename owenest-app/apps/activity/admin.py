from django.contrib import admin

from apps.core.admin import ReadOnlyAdmin

from .models import Activity


@admin.register(Activity)
class ActivityAdmin(ReadOnlyAdmin):
    list_display = ["nest", "actor", "verb", "target_id", "created_at"]

    def has_delete_permission(self, request, obj=None):
        return False
