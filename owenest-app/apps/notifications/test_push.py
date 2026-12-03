from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings

from apps.core.testing import client_for, make_nest, make_user

from . import push
from .models import Notification, PushDevice

WEB = {"apiKey": "k", "projectId": "p", "messagingSenderId": "1", "appId": "a"}


class FakeResponse:
    def __init__(self, status, body=None):
        self.status_code, self.ok, self._body = status, status < 400, body or {}
        self.text = str(self._body)

    def json(self):
        return self._body


class DeviceApiTests(TestCase):
    def setUp(self):
        self.ali, self.berk = make_user("ali"), make_user("berk")
        self.url = "/api/v1/notifications/devices/"

    def test_register_moves_token_between_accounts(self):
        self.assertEqual(client_for(self.ali).post(self.url, {"token": "t1"}, format="json").status_code, 204)
        client_for(self.berk).post(self.url, {"token": "t1"}, format="json")
        self.assertEqual(list(PushDevice.objects.values_list("user", flat=True)), [self.berk.id])

    def test_cannot_delete_someone_elses_device(self):
        PushDevice.objects.create(user=self.ali, token="t1")
        client_for(self.berk).delete(self.url, {"token": "t1"}, format="json")
        self.assertTrue(PushDevice.objects.filter(token="t1").exists())
        client_for(self.ali).delete(self.url, {"token": "t1"}, format="json")
        self.assertFalse(PushDevice.objects.exists())

    def test_device_count_is_capped(self):
        for i in range(push.MAX_DEVICES + 3):
            push.add_device(self.ali, f"t{i}")
        self.assertEqual(PushDevice.objects.filter(user=self.ali).count(), push.MAX_DEVICES)

    def test_requires_login(self):
        self.assertEqual(client_for().post(self.url, {"token": "t"}, format="json").status_code, 403)

    @override_settings(FIREBASE_CREDENTIALS="/nonexistent.json")
    def test_missing_credentials_disable_push(self):
        push._client.cache_clear()
        self.addCleanup(push._client.cache_clear)
        self.assertIsNone(push._client())

    def test_push_config(self):
        with override_settings(FIREBASE_VAPID_KEY=""):
            body = client_for(self.ali).get("/api/v1/notifications/push-config/").json()
        self.assertEqual(body, {"enabled": False})
        with override_settings(FIREBASE_WEB=WEB, FIREBASE_VAPID_KEY="v"):
            body = client_for(self.ali).get("/api/v1/notifications/push-config/").json()
        self.assertEqual(body, {"enabled": True, "firebase": WEB, "vapidKey": "v"})


class FcmChannelTests(TestCase):
    def setUp(self):
        cache.clear()
        self.ali, self.berk = make_user("ali"), make_user("berk")
        self.nest = make_nest(self.ali, self.berk)
        PushDevice.objects.create(user=self.berk, token="good")
        PushDevice.objects.create(user=self.berk, token="gone")
        self.session = mock.Mock()
        self.session.post.side_effect = lambda url, json, timeout: (
            FakeResponse(404) if json["message"]["token"] == "gone" else FakeResponse(200)
        )
        patcher = mock.patch.object(push, "_client", return_value=(self.session, "https://fcm/send"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_sends_personal_details_and_prunes_dead_tokens(self):
        data = {
            "title": "Kira",
            "amount": "18000.00",
            "payers": {str(self.ali.id): "18000.00"},
            "shares": {str(self.ali.id): "9000.00", str(self.berk.id): "9000.00"},
            "note": "Kasım",
        }
        n = Notification.objects.create(
            user=self.berk, actor=self.ali, nest=self.nest, verb="expense.created", data=data
        )
        push.fcm([n])
        self.assertEqual(self.session.post.call_count, 2)
        data = self.session.post.call_args_list[0].kwargs["json"]["message"]["data"]
        self.assertEqual(data["title"], "Kira · ₺18.000")
        self.assertEqual(data["body"], "ali ekledi, Ev. Ödeyen: ali. Senin payın ₺9.000. Not: Kasım")
        self.assertEqual(data["url"], f"/nests/{self.nest.id}")
        self.assertEqual(list(PushDevice.objects.values_list("token", flat=True)), ["good"])

    def test_unregistered_error_code_prunes_token(self):
        self.session.post.side_effect = lambda url, json, timeout: FakeResponse(
            400, {"error": {"details": [{"errorCode": "UNREGISTERED"}]}}
        )
        push.fcm([Notification.objects.create(user=self.berk, verb="member.joined", nest=self.nest)])
        self.assertFalse(PushDevice.objects.exists())
