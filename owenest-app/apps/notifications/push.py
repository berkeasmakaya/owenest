"""Web push through the FCM HTTP v1 API."""

import logging
from collections import defaultdict
from decimal import Decimal, InvalidOperation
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


SYMBOLS = {"TRY": "₺", "EUR": "€", "USD": "$", "GBP": "£"}


def money(amount, currency="TRY"):
    """'16000.50' -> '₺16.000,50' (whole amounts drop the decimals)."""
    try:
        value = Decimal(str(amount))
    except InvalidOperation, TypeError:
        return ""
    whole, cents = f"{abs(value):,.2f}".split(".")
    text = whole.replace(",", ".") + ("" if cents == "00" else f",{cents}")
    return f"{'-' if value < 0 else ''}{SYMBOLS.get(currency, currency + ' ')}{text}"


def _people(ids, nest_members, me):
    return ", ".join("sen" if int(i) == me else nest_members.get(int(i), "biri") for i in ids)


def _expense_text(n, d, cur, actor):
    title = d.get("title", "")
    verb = {"expense.created": "ekledi", "expense.updated": "düzenledi", "expense.deleted": "sildi"}[n.verb]
    head = f"{title} · {money(d.get('amount'), cur)}" if d.get("amount") else title
    lines = [f"{actor} {verb}" + (f", {n.nest.name}" if n.nest_id else "") + "."]
    if n.verb != "expense.deleted":
        payers = d.get("payers") or {}
        share = (d.get("shares") or {}).get(str(n.user_id))
        names = {m.pk: m.label for m in _members(n)} if payers else {}
        if payers:
            lines.append(f"Ödeyen: {_people(payers, names, n.user_id)}.")
        if share and str(n.user_id) not in payers:
            lines.append(f"Senin payın {money(share, cur)}.")
        elif share:
            paid = Decimal(payers[str(n.user_id)]) - Decimal(share)
            if paid > 0:
                lines.append(f"Payın {money(share, cur)}, {money(paid, cur)} alacaklısın.")
    if d.get("note"):
        lines.append(f"Not: {d['note']}")
    return head, " ".join(lines)


def _members(n):
    from apps.accounts.models import User

    return User.objects.filter(memberships__nest_id=n.nest_id).only("id", "username", "display_name")


def _recurring_body(d, cur):
    share = money(d["share"], cur) if d.get("share") and Decimal(str(d["share"])) else ""
    if d.get("owes") and d.get("payer"):
        return f"Bu ayın kaydı eklendi. Payın {share}, {d['payer']} ödedi; ona ödeyeceksin."
    if d.get("owes"):
        return f"Bu ayın kaydı eklendi. Payın {share}."
    return "Bu ayın kaydı eklendi."


def push_text(n):
    """Title and body for one notification, written for its recipient."""
    actor = n.actor.label if n.actor_id else "Biri"
    group = n.nest.name if n.nest_id else "OweNest"
    cur = n.nest.currency if n.nest_id else "TRY"
    d = n.data
    if n.verb in ("expense.created", "expense.updated", "expense.deleted"):
        return _expense_text(n, d, cur, actor)
    if n.verb == "settlement.created":
        amount = money(d.get("amount"), cur)
        if d.get("to_user") == n.user_id:
            body = f"{actor} sana {amount} ödedi."
        elif d.get("from_user") == n.user_id:
            body = f"{actor} senden {amount} aldığını kaydetti."
        else:
            body = f"{actor} {amount} ödeme kaydetti."
        if d.get("note"):
            body += f" Not: {d['note']}"
        return f"Ödeme · {group}", body
    if n.verb == "recurring.created":
        return f"{d.get('title', '')} · {group}", _recurring_body(d, d.get("currency") or cur)
    bodies = {
        "reminder.weekly": "Bu grupta açık borcun var.",
        "reminder.nudge": f"{actor} borcunu hatırlattı.",
        "member.joined": f"{actor} gruba katıldı.",
        "recurring.failed": f"Düzenli harcama durduruldu: {d.get('title', '')}",
    }
    return group, bodies.get(n.verb, "Yeni bir gelişme var.")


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
