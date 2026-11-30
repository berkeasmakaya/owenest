from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.generics import ListAPIView

from apps.accounts.serializers import MemberSerializer
from apps.nests.models import Nest

from .models import Activity


class ActivitySerializer(serializers.ModelSerializer):
    actor = MemberSerializer(allow_null=True)

    class Meta:
        model = Activity
        fields = ["id", "verb", "actor", "target_id", "data", "created_at"]


class ActivityList(ListAPIView):
    serializer_class = ActivitySerializer

    def get_queryset(self):
        nest = get_object_or_404(Nest, pk=self.kwargs["nest_pk"], memberships__user=self.request.user)
        return Activity.objects.filter(nest=nest).select_related("actor")
