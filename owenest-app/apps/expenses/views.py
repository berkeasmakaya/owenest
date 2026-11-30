from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied

from apps.nests.models import Nest
from apps.nests.permissions import can_edit_record

from .models import Expense, Settlement
from .serializers import ExpenseSerializer, SettlementSerializer


class NestScopedMixin:
    """Restricts queries to the user's nests."""

    def get_nest(self):
        if not hasattr(self, "_nest"):
            self._nest = get_object_or_404(Nest, pk=self.kwargs["nest_pk"], memberships__user=self.request.user)
        return self._nest

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "nest": self.get_nest()}

    def perform_create(self, serializer):
        serializer.save(nest=self.get_nest(), created_by=self.request.user)

    def _require_editor(self, record):
        if not can_edit_record(self.request.user, record):
            raise PermissionDenied("Bu kaydı sadece ekleyen kişi ya da grup sahibi değiştirebilir.")

    def perform_update(self, serializer):
        self._require_editor(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._require_editor(instance)
        instance.delete()


class ExpenseViewSet(NestScopedMixin, viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer

    def get_queryset(self):
        return Expense.objects.filter(nest=self.get_nest()).prefetch_related("shares__user")


class SettlementViewSet(NestScopedMixin, viewsets.ModelViewSet):
    serializer_class = SettlementSerializer
    http_method_names = ["get", "post", "delete"]

    def get_queryset(self):
        return Settlement.objects.filter(nest=self.get_nest())
