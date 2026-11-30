from rest_framework import serializers

from apps.accounts.serializers import PublicUserSerializer

from .models import Nest


class NestSerializer(serializers.ModelSerializer):
    members = PublicUserSerializer(many=True, read_only=True)

    class Meta:
        model = Nest
        fields = ["id", "name", "kind", "currency", "invite_code", "members", "is_archived", "created_at"]
        read_only_fields = ["id", "invite_code", "members", "created_at"]
