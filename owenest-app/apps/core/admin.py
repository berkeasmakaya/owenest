from django.contrib import admin


class ReadOnlyAdmin(admin.ModelAdmin):
    """Money records change only through services that keep invariants."""

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
