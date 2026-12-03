"""Web push through the FCM HTTP v1 API."""

import logging
from collections import defaultdict
from functools import cache
from pathlib import Path

from django.conf import settings

from .channels import register
from .models import PushDevice

log = logging.getLogger(__name__)
SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
MAX_DEVICES = 10


@cache
def _client():
    path = settings.FIREBASE_CREDENTIALS
    if not path or not Path(path).is_file():
        return None
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    creds = service_account.Credentials.from_service_account_file(path, scopes=[SCOPE])
    url = f"https://fcm.googleapis.com/v1/projects/{creds.project_id}/messages:send"
    return AuthorizedSession(creds), url


def _recurring_body(d):
    title = d.get("title", "")
    if d.get("owes") and d.get("payer"):
        return f"{title} bu ay eklendi. Payını ödeyeceğin kişi: {d['payer']}."
    if d.get("owes"):
        return f"{title} bu ay eklendi. Payın cüzdanına yazıldı."
    return f"{title} bu ay eklendi."


def push_text(n):
    """Title and body without amounts or IBANs."""
    actor = n.actor.label if n.actor_id else "Biri"
    title = n.nest.name if n.nest_id else "OweNest"
    d = n.data
    bodies = {
        "expense.created": f"{actor} yeni harcama ekledi: {d.get('title', '')}",
        "expense.updated": f"{actor} bir harcamayı düzenledi: {d.get('title', '')}",
        "expense.deleted": f"{actor} bir harcamayı sildi: {d.get('title', '')}",
        "settlement.created": f"{actor} bir ödeme kaydetti",
        "reminder.weekly": "Bu grupta açık borcun var",
        "reminder.nudge": f"{actor} borcunu hatırlattı",
        "member.joined": f"{actor} gruba katıldı",
        "recurring.created": _recurring_body(d),
        "recurring.failed": f"Düzenli harcama durduruldu: {d.get('title', '')}",
    }
    return title, bodies.get(n.verb, "Yeni bir gelişme var")


def _is_dead(response):
    if response.status_code == 404:
        return True
    try:
        details = response.json()["error"].get("details", [])
    except ValueError, KeyError, AttributeError:
        return False
    return any(x.get("errorCode") == "UNREGISTERED" for x in details)


@register
def fcm(notifications):
    client = _client()
    if client is None or not notifications:
        return
    session, url = client
    tokens = defaultdict(list)
    for device in PushDevice.objects.filter(user_id__in={n.user_id for n in notifications}):
        tokens[device.user_id].append(device.token)
    dead = []
    for n in notifications:
        title, body = push_text(n)
        link = f"/nests/{n.nest_id}" if n.nest_id else "/notifications"
        for token in tokens[n.user_id]:
            message = {
                "token": token,
                "data": {"title": title, "body": body, "url": link, "tag": f"n{n.pk}"},
                "webpush": {"headers": {"TTL": "86400", "Urgency": "normal"}},
            }
            try:
                response = session.post(url, json={"message": message}, timeout=10)
            except Exception:
                log.warning("FCM request failed", exc_info=True)
                continue
            if _is_dead(response):
                dead.append(token)
            elif not response.ok:
                log.warning("FCM %s: %s", response.status_code, response.text[:200])
    if dead:
        PushDevice.objects.filter(token__in=dead).delete()


def add_device(user, token):
    PushDevice.objects.update_or_create(token=token, defaults={"user": user})
    stale = PushDevice.objects.filter(user=user).order_by("-last_seen").values_list("pk", flat=True)[MAX_DEVICES:]
    PushDevice.objects.filter(pk__in=list(stale)).delete()
