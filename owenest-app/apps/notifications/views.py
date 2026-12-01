from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.serializers import MemberSerializer

from .models import Notification, NotificationSettings, PushDevice
from .push import add_device


class NotificationSerializer(serializers.ModelSerializer):
    actor = MemberSerializer(allow_null=True)
    nest = serializers.SerializerMethodField()
    read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ["id", "verb", "nest", "actor", "data", "read", "created_at"]

    def get_nest(self, n) -> dict | None:
        return {"id": n.nest_id, "name": n.nest.name, "currency": n.nest.currency} if n.nest_id else None

    def get_read(self, n) -> bool:
        return n.read_at is not None


class SettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationSettings
        fields = ["expenses", "payments", "reminders", "group"]


class MarkRead(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), required=False, max_length=200)


class DeviceSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=512)


class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).select_related("nest", "actor")

    @extend_schema(responses=inline_serializer("Unread", {"count": serializers.IntegerField()}))
    @action(detail=False)
    def unread(self, request):
        return Response({"count": self.get_queryset().filter(read_at__isnull=True).count()})

    @extend_schema(request=MarkRead, responses={204: None})
    @action(detail=False, methods=["post"])
    def read(self, request):
        data = MarkRead(data=request.data)
        data.is_valid(raise_exception=True)
        qs = self.get_queryset().filter(read_at__isnull=True)
        if "ids" in data.validated_data:
            qs = qs.filter(pk__in=data.validated_data["ids"])
        qs.update(read_at=timezone.now())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(request=SettingsSerializer, responses=SettingsSerializer)
    @action(detail=False, methods=["get", "patch"], url_path="settings")
    def preferences(self, request):
        obj, _ = NotificationSettings.objects.get_or_create(user=request.user)
        if request.method == "PATCH":
            serializer = SettingsSerializer(obj, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)
        return Response(SettingsSerializer(obj).data)

    @extend_schema(request=DeviceSerializer, responses={204: None})
    @action(detail=False, methods=["post", "delete"])
    def devices(self, request):
        data = DeviceSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        token = data.validated_data["token"]
        if request.method == "POST":
            add_device(request.user, token)
        else:
            PushDevice.objects.filter(user=request.user, token=token).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(responses=inline_serializer("PushConfig", {"enabled": serializers.BooleanField()}))
    @action(detail=False, url_path="push-config")
    def push_config(self, request):
        web = settings.FIREBASE_WEB
        if not (all(web.values()) and settings.FIREBASE_VAPID_KEY):
            return Response({"enabled": False})
        return Response({"enabled": True, "firebase": web, "vapidKey": settings.FIREBASE_VAPID_KEY})
