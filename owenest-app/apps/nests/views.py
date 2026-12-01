from django.db import transaction
from django.db.models import Prefetch
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from apps.accounts.models import User
from apps.core.throttles import JoinThrottle
from apps.expenses.balances import nest_balances, user_nets

from . import services
from .models import Membership, Nest, new_invite_code
from .permissions import is_owner
from .serializers import JoinSerializer, MemberActionSerializer, NestSerializer


class NestViewSet(viewsets.ModelViewSet):
    serializer_class = NestSerializer
    pagination_class = None
    lookup_value_converter = "int"

    def get_queryset(self):
        members = User.objects.only("id", "username", "display_name", "iban", "iban_holder")
        return (
            Nest.objects.filter(memberships__user=self.request.user)
            .prefetch_related(
                Prefetch("members", queryset=members),
                Prefetch("memberships", queryset=Membership.objects.only("nest_id", "user_id", "role")),
            )
            .order_by("is_archived", "-created_at")
        )

    def list(self, request, *args, **kwargs):
        nests = list(self.get_queryset())
        nets = user_nets(request.user, [n.pk for n in nests])
        return Response(
            self.get_serializer(nests, many=True, context={**self.get_serializer_context(), "nets": nets}).data
        )

    def retrieve(self, request, *args, **kwargs):
        nest = self.get_object()
        nets = user_nets(request.user, [nest.pk])
        return Response(self.get_serializer(nest, context={**self.get_serializer_context(), "nets": nets}).data)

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
        services.delete_nest(instance)

    @extend_schema(request=JoinSerializer, responses=NestSerializer)
    @action(detail=False, methods=["post"], throttle_classes=[JoinThrottle])
    def join(self, request):
        data = JoinSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        nest = Nest.objects.filter(invite_code=data.validated_data["invite_code"].strip(), is_archived=False).first()
        if nest is None:
            raise NotFound("Davet kodu geçersiz.")
        services.join(nest, request.user)
        return Response(NestSerializer(self.get_queryset().get(pk=nest.pk)).data, status=status.HTTP_200_OK)

    @extend_schema(request=None, responses={200: None})
    @action(detail=True, methods=["post"])
    def rotate_invite(self, request, pk=None):
        nest = self.get_object()
        self._require_owner(nest)
        nest.invite_code = new_invite_code()
        nest.save(update_fields=["invite_code"])
        return Response({"invite_code": nest.invite_code})

    @extend_schema(request=None, responses={204: None})
    @action(detail=True, methods=["post"])
    def leave(self, request, pk=None):
        services.leave(self.get_object(), request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(request=MemberActionSerializer, responses={204: None})
    @action(detail=True, methods=["post"])
    def remove_member(self, request, pk=None):
        nest = self.get_object()
        self._require_owner(nest)
        data = MemberActionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.remove_member(nest, request.user, data.validated_data["user"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(request=MemberActionSerializer, responses={204: None})
    @action(detail=True, methods=["post"])
    def transfer_ownership(self, request, pk=None):
        data = MemberActionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.transfer_ownership(self.get_object(), request.user, data.validated_data["user"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(request=MemberActionSerializer, responses={204: None})
    @action(detail=True, methods=["post"])
    def remind(self, request, pk=None):
        data = MemberActionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        services.nudge(self.get_object(), request.user, data.validated_data["user"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(responses={200: None})
    @action(detail=True, methods=["get"])
    def balances(self, request, pk=None):
        return Response(nest_balances(self.get_object()))
