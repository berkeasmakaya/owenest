from django.contrib.auth import password_validation
from rest_framework import serializers

from .models import User
from .validators import normalize_iban, validate_iban


class UserSerializer(serializers.ModelSerializer):
    label = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "display_name", "label", "iban", "iban_holder"]
        read_only_fields = ["id", "username", "email"]

    def validate_iban(self, value):
        if not value:
            return ""
        validate_iban(value)
        return normalize_iban(value)


class MemberSerializer(serializers.ModelSerializer):
    """What nest members see about each other."""

    label = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "label", "iban", "iban_holder"]


class RegisterSerializer(serializers.ModelSerializer):
    username = serializers.RegexField(
        r"^[a-zA-Z0-9_.]{3,30}$",
        error_messages={
            "invalid": "Kullanıcı adı 3-30 karakter; harf, rakam, nokta veya alt çizgi olmalı.",
        },
    )
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, max_length=128)

    class Meta:
        model = User
        fields = ["username", "email", "display_name", "password"]

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Bu kullanıcı adı alınmış.")
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Bu e-posta ile bir hesap var.")
        return value

    def validate(self, attrs):
        password_validation.validate_password(
            attrs["password"], User(**{k: v for k, v in attrs.items() if k != "password"})
        )
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=254)
    password = serializers.CharField(max_length=128)


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(max_length=128)
    new_password = serializers.CharField(max_length=128)

    def validate_current_password(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Mevcut şifre hatalı.")
        return value

    def validate_new_password(self, value):
        password_validation.validate_password(value, self.context["request"].user)
        return value
