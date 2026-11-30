from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.models import User
from apps.core.idempotency import idempotent
from apps.core.pagination import DefaultCursorPagination
from apps.nests.models import Nest
from apps.nests.permissions import is_owner

from . import services
from .models import Expense, ExpenseItem, Settlement
from .serializers import ExpenseInput, ExpenseSerializer, SettlementInput, SettlementSerializer


class DatedPagination(DefaultCursorPagination):
    ordering = ("-date", "-id")


class NestScopedMixin:
    """Restricts every query to a nest the user belongs to."""

    pagination_class = DatedPagination
    lookup_value_converter = "int"

    def get_nest(self):
        if not hasattr(self, "_nest"):
            self._nest = get_object_or_404(Nest, pk=self.kwargs["nest_pk"], memberships__user=self.request.user)
        return self._nest

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if "nest_pk" in self.kwargs:
            context["is_owner"] = is_owner(self.request.user, self.get_nest())
        return context

    def require_editor(self, record):
        if record.created_by_id != self.request.user.pk and not is_owner(self.request.user, self.get_nest()):
            raise PermissionDenied("Bu kaydı sadece ekleyen kişi ya da grup sahibi değiştirebilir.")


member_only = User.objects.only("id", "username", "display_name", "iban", "iban_holder")


class ExpenseViewSet(NestScopedMixin, viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    http_method_names = ["get", "post", "put", "delete"]

    def get_queryset(self):
        qs = (
            Expense.objects.filter(nest=self.get_nest())
            .select_related("created_by")
            .prefetch_related(
                Prefetch("payers__user", queryset=member_only),
                Prefetch("shares__user", queryset=member_only),
                Prefetch(
                    "items",
                    queryset=ExpenseItem.objects.prefetch_related(Prefetch("participants", queryset=member_only)),
                ),
            )
        )
        if category := self.request.query_params.get("category"):
            qs = qs.filter(category=category)
        return qs

    def _respond(self, expense, code):
        expense = self.get_queryset().get(pk=expense.pk)
        return Response(self.get_serializer(expense).data, status=code)

    @extend_schema(request=ExpenseInput, responses={201: ExpenseSerializer})
    @idempotent
    def create(self, request, *args, **kwargs):
        data = ExpenseInput(data=request.data)
        data.is_valid(raise_exception=True)
        expense = services.create_expense(self.get_nest(), request.user, data.validated_data)
        return self._respond(expense, status.HTTP_201_CREATED)

    @extend_schema(request=ExpenseInput, responses=ExpenseSerializer)
    def update(self, request, *args, **kwargs):
        expense = self.get_object()
        self.require_editor(expense)
        data = ExpenseInput(data=request.data)
        data.is_valid(raise_exception=True)
        expense = services.update_expense(expense, request.user, data.validated_data)
        return self._respond(expense, status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        expense = self.get_object()
        self.require_editor(expense)
        services.delete_expense(expense, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SettlementViewSet(
    NestScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = SettlementSerializer

    def get_queryset(self):
        return Settlement.objects.filter(nest=self.get_nest()).select_related("from_user", "to_user", "created_by")

    @extend_schema(request=SettlementInput, responses={201: SettlementSerializer})
    @idempotent
    def create(self, request, *args, **kwargs):
        data = SettlementInput(data=request.data)
        data.is_valid(raise_exception=True)
        settlement = services.record_settlement(self.get_nest(), request.user, data.validated_data)
        return Response(
            self.get_serializer(self.get_queryset().get(pk=settlement.pk)).data, status=status.HTTP_201_CREATED
        )

    def destroy(self, request, *args, **kwargs):
        settlement = self.get_object()
        self.require_editor(settlement)
        services.delete_settlement(settlement, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
