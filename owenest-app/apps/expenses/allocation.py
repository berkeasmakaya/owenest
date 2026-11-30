"""Pure split math on integer minor units (kuruş/cent)."""

import math
from fractions import Fraction


class SplitError(ValueError):
    def __init__(self, message, field="split"):
        super().__init__(message)
        self.field = field


def allocate(total, weights):
    """Split total by weights; largest remainder, sums exactly."""
    weights = {k: Fraction(w) for k, w in weights.items() if w > 0}
    if not weights:
        raise SplitError("En az bir kişi seçilmeli.")
    weight_sum = sum(weights.values())
    exact = {k: total * w / weight_sum for k, w in weights.items()}
    result = {k: math.floor(v) for k, v in exact.items()}
    leftover = total - sum(result.values())
    by_remainder = sorted(weights, key=lambda k: (-(exact[k] - result[k]), k))
    for k in by_remainder[:leftover]:
        result[k] += 1
    return result


def split_equal(total, participants):
    return allocate(total, dict.fromkeys(participants, 1))


def split_exact(total, amounts):
    if any(v < 0 for v in amounts.values()):
        raise SplitError("Tutarlar negatif olamaz.")
    diff = total - sum(amounts.values())
    if diff:
        raise SplitError(f"Paylar toplamı tutardan {abs(diff) / 100:.2f} {'az' if diff > 0 else 'fazla'}.")
    return {k: v for k, v in amounts.items() if v > 0}


def split_percent(total, percents):
    if any(p < 0 for p in percents.values()):
        raise SplitError("Yüzdeler negatif olamaz.")
    if sum(percents.values()) != 100:
        raise SplitError("Yüzdelerin toplamı 100 olmalı.")
    return allocate(total, percents)


def split_shares(total, units):
    if any(u < 0 for u in units.values()):
        raise SplitError("Pay sayıları negatif olamaz.")
    return allocate(total, units)


def split_items(items):
    """items: [(amount_minor, [participants])]. Returns (total, shares)."""
    if not items:
        raise SplitError("En az bir kalem eklenmeli.", field="items")
    weights = {}
    for amount, participants in items:
        if amount <= 0:
            raise SplitError("Kalem tutarı sıfırdan büyük olmalı.", field="items")
        if not participants:
            raise SplitError("Her kalemde en az bir kişi seçilmeli.", field="items")
        unique = set(participants)
        for user in unique:
            weights[user] = weights.get(user, 0) + Fraction(amount, len(unique))
    total = sum(amount for amount, _ in items)
    return total, allocate(total, weights)


def check_payers(total, payers):
    if not payers or any(v <= 0 for v in payers.values()):
        raise SplitError("Ödeyen tutarları sıfırdan büyük olmalı.", field="payers")
    diff = total - sum(payers.values())
    if diff:
        raise SplitError("Ödenen tutarlar toplamı harcama tutarına eşit olmalı.", field="payers")
    return payers


def simplify_debts(net):
    """Greedy min-cash-flow. net: {user: minor}, must sum to 0."""
    if sum(net.values()) != 0:
        raise ValueError("Balances do not net to zero.")
    debtors = sorted(((-v, k) for k, v in net.items() if v < 0), key=lambda x: (-x[0], x[1]))
    creditors = sorted(((v, k) for k, v in net.items() if v > 0), key=lambda x: (-x[0], x[1]))
    transfers = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        owe, debtor = debtors[i]
        due, creditor = creditors[j]
        pay = min(owe, due)
        transfers.append((debtor, creditor, pay))
        debtors[i] = (owe - pay, debtor)
        creditors[j] = (due - pay, creditor)
        i += debtors[i][0] == 0
        j += creditors[j][0] == 0
    return transfers
