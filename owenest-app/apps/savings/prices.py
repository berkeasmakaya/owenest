import logging
import re
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

import requests
from django.utils import timezone

from .models import Asset, Price

log = logging.getLogger(__name__)
TIMEOUT = 10
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; OweNest)"}
TRUNCGIL = "https://finans.truncgil.com/v3/today.json"
TCMB = "https://www.tcmb.gov.tr/kurlar/today.xml"
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{}.IS?range=1d&interval=1d"
# truncgil key -> (kind, code)
TRUNCGIL_KEYS = {
    "USD": ("fx", "USD"),
    "EUR": ("fx", "EUR"),
    "GBP": ("fx", "GBP"),
    "gram-altin": ("gold", "gram"),
    "ceyrek-altin": ("gold", "ceyrek"),
    "yarim-altin": ("gold", "yarim"),
    "tam-altin": ("gold", "tam"),
    "cumhuriyet-altini": ("gold", "cumhuriyet"),
    "gumus": ("silver", "gram"),
}
STOCK_CODE = re.compile(r"[A-Z0-9]{2,8}")


def _num(value):
    """'6.155,20', '%2,81' or 50.88 -> Decimal."""
    if isinstance(value, int | float):
        return Decimal(str(value))
    text = str(value).replace("%", "").replace("$", "").strip()
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def fetch_truncgil():
    data = requests.get(TRUNCGIL, headers=HEADERS, timeout=TIMEOUT).json()
    out = {}
    for key, ref in TRUNCGIL_KEYS.items():
        row = data.get(key) or {}
        # "Buying" is what a dealer pays you: the honest value of a holding.
        price = _num(row.get("Buying", ""))
        if price:
            out[ref] = (price, _num(row.get("Change", "")))
    return out


def fetch_tcmb():
    root = ET.fromstring(requests.get(TCMB, headers=HEADERS, timeout=TIMEOUT).content)  # noqa: S314 (trusted host)
    out = {}
    for code in ("USD", "EUR", "GBP"):
        node = root.find(f"./Currency[@Kod='{code}']/ForexBuying")
        if node is not None and node.text:
            out[("fx", code)] = (Decimal(node.text), None)
    return out


def fetch_stock(code):
    meta = requests.get(YAHOO.format(code), headers=HEADERS, timeout=TIMEOUT).json()["chart"]["result"][0]["meta"]
    price = meta.get("regularMarketPrice")
    if not price or meta.get("currency") != "TRY":
        return None
    pct = meta.get("regularMarketChangePercent")
    return Decimal(str(price)), Decimal(str(round(pct, 2))) if pct is not None else None


def _save(found, source):
    now = timezone.now()
    for (kind, code), (price, pct) in found.items():
        Price.objects.update_or_create(
            kind=kind, code=code, defaults={"price": price, "change_pct": pct, "source": source, "fetched_at": now}
        )


def refresh_all():
    try:
        _save(fetch_truncgil(), "truncgil")
    except Exception:  # noqa: BLE001 (any provider failure keeps last prices)
        log.warning("truncgil prices failed", exc_info=True)
        try:
            _save(fetch_tcmb(), "tcmb")
        except Exception:  # noqa: BLE001
            log.warning("tcmb prices failed", exc_info=True)
    codes = Asset.objects.filter(kind=Asset.Kind.STOCK).values_list("code", flat=True).distinct()
    for code in codes:
        refresh_stock(code)


def refresh_stock(code):
    try:
        found = fetch_stock(code)
    except Exception:  # noqa: BLE001
        log.info("stock price failed for %s", code, exc_info=True)
        return False
    if found:
        _save({("stock", code): found}, "yahoo")
    return bool(found)
