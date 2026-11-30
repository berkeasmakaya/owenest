from django.db import transaction
from django.db.models import Prefetch
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from apps.core.throttles import JoinThrottle
from apps.expenses.balances import nest_balances

from .models import Membership, Nest, new_invite_code
from .permissions import is_owner
from .serializers import JoinSerializer, NestSerializer


class NestViewSet(viewsets.ModelViewSet):
    serializer_class = NestSerializer
    lookup_value_converter = "int"
    pagination_class = None

    def get_queryset(self):
        return (
            Nest.objects.filter(memberships__user=self.request.user)
            .prefetch_related(
                "members", Prefetch("memberships", queryset=Membership.objects.only("nest_id", "user_id", "role"))
            )
            .order_by("is_archived", "-created_at")
        )

    def _require_owner(self, nest):
        if not is_owner(self.request.user, nest):
            raise PermissionDenied("Bu işlemi sadece grup sahibi yapabilir.")

    @transaction.atomic
    def perform_create(self, serializer):
        nest = serializer.save(created_by=self.request.user)
        Membership.objects.create(nest=nest, user=self.request.user, role=Membership.Role.OWNER)

    def perform_update(self, serializer):
        self._require_owner(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._require_owner(instance)
        instance.delete()

    @action(detail=False, methods=["post"], throttle_classes=[JoinThrottle])
    def join(self, request):
        data = JoinSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        nest = Nest.objects.filter(invite_code=data.validated_data["invite_code"].strip(), is_archived=False).first()
        if nest is None:
            raise NotFound("Davet kodu geçersiz.")
        Membership.objects.get_or_create(nest=nest, user=request.user)
        return Response(NestSerializer(self.get_queryset().get(pk=nest.pk)).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def rotate_invite(self, request, pk=None):
        nest = self.get_object()
        self._require_owner(nest)
        nest.invite_code = new_invite_code()
        nest.save(update_fields=["invite_code"])
        return Response({"invite_code": nest.invite_code})

    @action(detail=True, methods=["get"])
    def balances(self, request, pk=None):
        return Response(nest_balances(self.get_object()))
