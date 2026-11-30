from fractions import Fraction

from django.test import SimpleTestCase
from hypothesis import given, settings
from hypothesis import strategies as st

from .allocation import (
    SplitError,
    allocate,
    check_payers,
    simplify_debts,
    split_equal,
    split_exact,
    split_items,
    split_percent,
    split_shares,
)
from .money import from_minor, to_minor

totals = st.integers(min_value=1, max_value=10**9)
users = st.lists(st.integers(min_value=1, max_value=500), min_size=1, max_size=25, unique=True)


class MoneyTests(SimpleTestCase):
    def test_round_trip(self):
        self.assertEqual(to_minor("12.34"), 1234)
        self.assertEqual(from_minor(1234), "12.34")
        self.assertEqual(from_minor(5), "0.05")

    def test_rejects_sub_cent(self):
        with self.assertRaises(ValueError):
            to_minor("1.005")


class SplitExamples(SimpleTestCase):
    def test_equal_three_way(self):
        self.assertEqual(split_equal(10000, [1, 2, 3]), {1: 3334, 2: 3333, 3: 3333})

    def test_percent(self):
        self.assertEqual(split_percent(20000, {1: 60, 2: 40}), {1: 12000, 2: 8000})

    def test_percent_must_total_100(self):
        with self.assertRaises(SplitError):
            split_percent(100, {1: 50, 2: 40})

    def test_shares_nights(self):
        # 2 nights vs 3 nights for 500.00
        self.assertEqual(split_shares(50000, {1: 2, 2: 3}), {1: 20000, 2: 30000})

    def test_exact_must_match(self):
        with self.assertRaisesMessage(SplitError, "az"):
            split_exact(1000, {1: 400, 2: 500})

    def test_items_receipt(self):
        # Milk shared by 1,2; wine only 3; bread shared by all.
        total, shares = split_items([(4000, [1, 2]), (30000, [3]), (1500, [1, 2, 3])])
        self.assertEqual(total, 35500)
        self.assertEqual(shares, {1: 2500, 2: 2500, 3: 30500})

    def test_payers_must_match_total(self):
        with self.assertRaises(SplitError):
            check_payers(1000, {1: 600, 2: 300})

    def test_simplify_chain(self):
        # A owes B 10, B owes C 10 -> A pays C directly.
        self.assertEqual(simplify_debts({1: -1000, 2: 0, 3: 1000}), [(1, 3, 1000)])


class SplitProperties(SimpleTestCase):
    @settings(max_examples=400)
    @given(totals, st.dictionaries(st.integers(1, 500), st.integers(1, 1000), min_size=1, max_size=25))
    def test_allocate_is_exact_and_fair(self, total, weights):
        result = allocate(total, weights)
        self.assertEqual(sum(result.values()), total)
        weight_sum = sum(weights.values())
        for user, amount in result.items():
            self.assertLess(abs(amount - Fraction(total * weights[user], weight_sum)), 1)

    @settings(max_examples=300)
    @given(totals, users)
    def test_equal_split_differs_by_at_most_one_cent(self, total, people):
        shares = split_equal(total, people)
        self.assertEqual(sum(shares.values()), total)
        self.assertLessEqual(max(shares.values()) - min(shares.values()), 1)

    @settings(max_examples=300)
    @given(st.lists(st.tuples(st.integers(1, 10**7), users), min_size=1, max_size=30))
    def test_items_sum_to_total(self, items):
        total, shares = split_items(items)
        self.assertEqual(total, sum(a for a, _ in items))
        self.assertEqual(sum(shares.values()), total)

    @settings(max_examples=400)
    @given(st.lists(st.integers(-(10**8), 10**8), min_size=1, max_size=30))
    def test_simplify_settles_everyone(self, values):
        net = dict(enumerate(values[:-1], start=1))
        net[len(values)] = -sum(net.values())
        transfers = simplify_debts(net)
        settled = dict(net)
        for debtor, creditor, amount in transfers:
            self.assertGreater(amount, 0)
            settled[debtor] += amount
            settled[creditor] -= amount
        self.assertTrue(all(v == 0 for v in settled.values()))
        self.assertLessEqual(len(transfers), max(len([v for v in net.values() if v]) - 1, 0))
