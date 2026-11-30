from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")
MAX_MINOR = 10**13


def to_minor(value):
    """'12.34' or Decimal -> 1234. Rejects more than 2 decimals."""
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Geçersiz tutar.") from exc
    if amount != amount.quantize(CENT):
        raise ValueError("Tutar en fazla 2 ondalık basamak olabilir.")
    return int(amount * 100)


def from_minor(minor):
    return str((Decimal(minor) / 100).quantize(CENT, rounding=ROUND_HALF_UP))
