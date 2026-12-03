from datetime import date

from django.test import TestCase

from apps.core.testing import client_for, make_nest, make_user
from apps.expenses.models import Expense
from apps.notifications.models import Notification

from .models import RecurringExpense, next_occurrence
from .services import run_one


class NextOccurrenceTests(TestCase):
    def test_strictly_after(self):
        self.assertEqual(next_occurrence(1, date(2026, 12, 1)), date(2027, 1, 1))
        self.assertEqual(next_occurrence(15, date(2026, 12, 1)), date(2026, 12, 15))
        self.assertEqual(next_occurrence(28, date(2027, 1, 31)), date(2027, 2, 28))

    def test_day_31_follows_month_length(self):
        runs, day = [], date(2026, 12, 31)
        for _ in range(4):
            day = next_occurrence(31, day)
            runs.append(day)
        self.assertEqual(runs, [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30)])

    def test_leap_year_february(self):
        self.assertEqual(next_occurrence(30, date(2028, 1, 30)), date(2028, 2, 29))
        self.assertEqual(next_occurrence(29, date(2027, 1, 29)), date(2027, 2, 28))
        self.assertEqual(next_occurrence(29, date(2027, 2, 28)), date(2027, 3, 29))

    def test_never_returns_same_or_past_day(self):
        start = date(2027, 1, 1)
        for day in range(1, 32):
            current = start
            for _ in range(30):
                following = next_occurrence(day, current)
                self.assertGreater(following, current)
                current = following


class RecurringTests(TestCase):
    def setUp(self):
        self.ali, self.berk = make_user("ali"), make_user("berk")
        self.nest = make_nest(self.ali, self.berk)
        self.url = f"/api/v1/nests/{self.nest.id}/recurring/"
        self.template = {
            "amount": "18000.00",
            "category": "rent",
            "payers": [{"user": self.ali.id}],
            "split": {"method": "equal", "participants": [self.ali.id, self.berk.id]},
        }

    def create(self, user=None, **extra):
        body = {"title": "Kira", "template": self.template, "day_of_month": 1, **extra}
        return client_for(user or self.ali).post(self.url, body, format="json")

    def test_create_and_run_due(self):
        res = self.create()
        self.assertEqual(res.status_code, 201, res.content)
        r = RecurringExpense.objects.get()
        r.next_run = date(2026, 11, 1)
        r.save()
        self.assertEqual(run_one(r.pk, today=date(2026, 11, 3)), 1)
        expense = Expense.objects.get()
        self.assertEqual((expense.title, expense.amount_minor, expense.date), ("Kira", 1_800_000, date(2026, 11, 1)))
        r.refresh_from_db()
        self.assertEqual(r.next_run, date(2026, 12, 1))
        self.assertEqual(run_one(r.pk, today=date(2026, 11, 3)), 0)  # not due again
        self.assertTrue(Notification.objects.filter(user=self.ali, verb="recurring.created").exists())

    def test_each_member_hears_their_share_and_payer(self):
        self.create(user=self.berk)  # berk sets it up, ali pays the landlord
        r = RecurringExpense.objects.get()
        r.next_run = date(2026, 11, 1)
        r.save()
        run_one(r.pk, today=date(2026, 11, 1))
        berk = Notification.objects.get(user=self.berk, verb="recurring.created").data
        self.assertEqual((berk["share"], berk["owes"], berk["payer"]), ("9000.00", True, self.ali.label))
        ali = Notification.objects.get(user=self.ali, verb="recurring.created").data
        self.assertEqual((ali["owes"], ali["payer"]), (False, ""))
        self.assertFalse(Notification.objects.filter(verb="expense.created").exists())

    def test_end_of_month_runs_in_short_months(self):
        self.create(day_of_month=31)
        r = RecurringExpense.objects.get()
        r.next_run = date(2027, 2, 28)
        r.save()
        self.assertEqual(run_one(r.pk, today=date(2027, 2, 28)), 1)
        self.assertEqual(Expense.objects.get().date, date(2027, 2, 28))
        r.refresh_from_db()
        self.assertEqual(r.next_run, date(2027, 3, 31))

    def test_catches_up_missed_months_with_a_cap(self):
        self.create()
        r = RecurringExpense.objects.get()
        r.next_run = date(2026, 5, 1)
        r.save()
        self.assertEqual(run_one(r.pk, today=date(2026, 11, 2)), 3)
        r.refresh_from_db()
        self.assertEqual(r.next_run, date(2026, 12, 1))

    def test_invalid_template_rejected(self):
        bad = {**self.template, "split": {"method": "percent", "entries": [{"user": self.ali.id, "value": "50"}]}}
        self.assertEqual(self.create(template=bad).status_code, 400)
        outsider = make_user("eve")
        stranger = {**self.template, "payers": [{"user": outsider.id}]}
        self.assertEqual(self.create(template=stranger).status_code, 400)
        self.assertEqual(self.create(template={**self.template, "evil": 1}).status_code, 400)

    def test_stops_and_tells_creator_when_template_breaks(self):
        self.create()
        r = RecurringExpense.objects.get()
        r.next_run = date(2026, 11, 1)
        r.save()
        self.nest.memberships.filter(user=self.berk).delete()  # Berk left
        self.assertEqual(run_one(r.pk, today=date(2026, 11, 1)), 0)
        r.refresh_from_db()
        self.assertFalse(r.active)
        self.assertTrue(r.last_error)
        self.assertTrue(Notification.objects.filter(user=self.ali, verb="recurring.failed").exists())
        self.assertEqual(Expense.objects.count(), 0)

    def test_permissions(self):
        rid = self.create().json()["id"]
        self.assertEqual(client_for(self.berk).delete(f"{self.url}{rid}/").status_code, 403)
        outsider = client_for(make_user("eve"))
        self.assertEqual(outsider.get(self.url).status_code, 404)
        self.assertEqual(client_for(self.berk).get(self.url).status_code, 200)
        self.assertEqual(
            client_for(self.ali).patch(f"{self.url}{rid}/", {"active": False}, format="json").status_code, 200
        )
        self.assertEqual(client_for(self.ali).delete(f"{self.url}{rid}/").status_code, 204)
