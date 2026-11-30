import string

from django.core.exceptions import ValidationError

_LETTERS = {c: str(i) for i, c in enumerate(string.ascii_uppercase, start=10)}
_LENGTHS = {"TR": 26, "DE": 22, "GB": 22, "FR": 27, "NL": 18, "IT": 27, "ES": 24}


def normalize_iban(value):
    return "".join(value.split()).upper()


def validate_iban(value):
    """ISO 13616 mod-97 checksum."""
    iban = normalize_iban(value)
    if not (15 <= len(iban) <= 34) or not iban[:2].isalpha() or not iban[2:4].isdigit() or not iban.isalnum():
        raise ValidationError("Geçerli bir IBAN girin.")
    expected = _LENGTHS.get(iban[:2])
    if expected and len(iban) != expected:
        raise ValidationError(f"{iban[:2]} IBAN'ı {expected} karakter olmalı.")
    digits = "".join(_LETTERS.get(c, c) for c in iban[4:] + iban[:4])
    if int(digits) % 97 != 1:
        raise ValidationError("IBAN doğrulanamadı, lütfen kontrol edin.")
