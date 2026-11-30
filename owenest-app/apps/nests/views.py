from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.expenses.balances import nest_balances

from .models import Membership, Nest
from .serializers import NestSerializer


class NestViewSet(viewsets.ModelViewSet):
    serializer_class = NestSerializer

    def get_queryset(self):
        return Nest.objects.filter(members=self.request.user).prefetch_related("members")

    def perform_create(self, serializer):
        nest = serializer.save(created_by=self.request.user)
        Membership.objects.create(nest=nest, user=self.request.user)

    @action(detail=False, methods=["post"])
    def join(self, request):
        nest = get_object_or_404(Nest, invite_code=request.data.get("invite_code", "").strip())
        Membership.objects.get_or_create(nest=nest, user=request.user)
        return Response(NestSerializer(nest).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"])
    def balances(self, request, pk=None):
        return Response(nest_balances(self.get_object()))
