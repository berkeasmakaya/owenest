from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, serializers, viewsets
from rest_framework.exceptions import PermissionDenied

from apps.accounts.serializers import MemberSerializer
from apps.nests.models import Nest
from apps.nests.permissions import is_owner

from .models import RecurringExpense, next_occurrence
from .services import validate_template

TEMPLATE_KEYS = {"amount", "category", "payers", "split", "note"}


class RecurringSerializer(serializers.ModelSerializer):
    created_by = MemberSerializer(read_only=True)
    template = serializers.JSONField()
    day_of_month = serializers.IntegerField(min_value=1, max_value=28)

    class Meta:
        model = RecurringExpense
        fields = [
            "id",
            "title",
            "template",
            "day_of_month",
            "next_run",
            "active",
            "last_error",
            "created_by",
            "created_at",
        ]
        read_only_fields = ["id", "next_run", "last_error", "created_by", "created_at"]

    def validate_template(self, value):
        if not isinstance(value, dict) or set(value) - TEMPLATE_KEYS:
            raise serializers.ValidationError("Geçersiz şablon.")
        return value

    def validate(self, attrs):
        nest, request = self.context["nest"], self.context["request"]
        if "template" in attrs or "title" in attrs:
            validate_template(
                nest,
                request.user,
                attrs.get("title", getattr(self.instance, "title", "")),
                attrs.get("template", getattr(self.instance, "template", {})),
            )
        return attrs


class RecurringViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = RecurringSerializer
    pagination_class = None
    lookup_value_converter = "int"
    http_method_names = ["get", "post", "patch", "delete"]

    def get_nest(self):
        if not hasattr(self, "_nest"):
            self._nest = get_object_or_404(Nest, pk=self.kwargs["nest_pk"], memberships__user=self.request.user)
        return self._nest

    def get_queryset(self):
        return (
            RecurringExpense.objects.filter(nest=self.get_nest()).select_related("created_by").order_by("day_of_month")
        )

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "nest": self.get_nest()}

    def _require_editor(self, obj):
        if obj.created_by_id != self.request.user.pk and not is_owner(self.request.user, self.get_nest()):
            raise PermissionDenied("Bu kaydı sadece oluşturan kişi ya da grup sahibi değiştirebilir.")

    def perform_create(self, serializer):
        today = timezone.localdate()
        day = serializer.validated_data["day_of_month"]
        serializer.save(nest=self.get_nest(), created_by=self.request.user, next_run=next_occurrence(day, today))

    def perform_update(self, serializer):
        self._require_editor(serializer.instance)
        extra = {}
        day = serializer.validated_data.get("day_of_month")
        reactivated = serializer.validated_data.get("active") and not serializer.instance.active
        if day or reactivated:
            extra["next_run"] = next_occurrence(day or serializer.instance.day_of_month, timezone.localdate())
        if reactivated:
            extra["last_error"] = ""
        serializer.save(**extra)

    def perform_destroy(self, instance):
        self._require_editor(instance)
        instance.delete()
