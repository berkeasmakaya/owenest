from django.contrib.auth import password_validation
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    label = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "display_name", "label", "iban", "iban_holder"]
        read_only_fields = ["id", "username"]

    def validate_iban(self, value):
        return value.replace(" ", "").upper()


class PublicUserSerializer(serializers.ModelSerializer):
    """Fields visible to nest members."""

    label = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "label", "iban", "iban_holder"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "display_name", "password"]

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
