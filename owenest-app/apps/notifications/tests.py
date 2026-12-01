from django.core.cache import cache
from django.test import TestCase

from apps.core.testing import client_for, make_nest, make_user

from .channels import CHANNELS, register
from .models import Notification
from .tasks import weekly_debt_reminders


def expense(nest, payer, people, amount="300.00"):
    return {
        "title": "Market",
        "amount": amount,
        "payers": [{"user": payer.id}],
        "split": {"method": "equal", "participants": [p.id for p in people]},
    }


class NotificationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.ali, self.berk, self.can = make_user("ali"), make_user("berk"), make_user("can")
        self.nest = make_nest(self.ali, self.berk, self.can)
        self.url = f"/api/v1/nests/{self.nest.id}"

    def verbs(self, user):
        return list(Notification.objects.filter(user=user).values_list("verb", flat=True))

    def test_expense_notifies_involved_people_but_not_actor(self):
        res = client_for(self.ali).post(
            f"{self.url}/expenses/", expense(self.nest, self.ali, [self.ali, self.berk]), format="json"
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(self.verbs(self.berk), ["expense.created"])
        self.assertEqual(self.verbs(self.ali), [])
        self.assertEqual(self.verbs(self.can), [])  # not part of this expense

    def test_opt_out_is_respected(self):
        client_for(self.berk).patch("/api/v1/notifications/settings/", {"expenses": False}, format="json")
        client_for(self.ali).post(
            f"{self.url}/expenses/", expense(self.nest, self.ali, [self.ali, self.berk]), format="json"
        )
        self.assertEqual(self.verbs(self.berk), [])

    def test_settlement_notifies_the_other_side(self):
        client_for(self.ali).post(
            f"{self.url}/expenses/", expense(self.nest, self.ali, [self.ali, self.berk]), format="json"
        )
        client_for(self.berk).post(
            f"{self.url}/settlements/",
            {"from_user": self.berk.id, "to_user": self.ali.id, "amount": "150.00"},
            format="json",
        )
        self.assertEqual(self.verbs(self.ali), ["settlement.created"])

    def test_list_unread_and_mark_read_are_private(self):
        client_for(self.ali).post(
            f"{self.url}/expenses/", expense(self.nest, self.ali, [self.ali, self.berk]), format="json"
        )
        berk = client_for(self.berk)
        self.assertEqual(berk.get("/api/v1/notifications/unread/").json(), {"count": 1})
        item = berk.get("/api/v1/notifications/").json()["results"][0]
        self.assertEqual(
            (item["verb"], item["nest"]["name"], item["actor"]["id"]), ("expense.created", "Ev", self.ali.id)
        )
        # Someone else cannot mark it read.
        client_for(self.can).post("/api/v1/notifications/read/", {"ids": [item["id"]]}, format="json")
        self.assertEqual(berk.get("/api/v1/notifications/unread/").json(), {"count": 1})
        berk.post("/api/v1/notifications/read/", {}, format="json")
        self.assertEqual(berk.get("/api/v1/notifications/unread/").json(), {"count": 0})
        self.assertEqual(client_for(self.can).get("/api/v1/notifications/").json()["results"], [])

    def test_join_notifies_existing_members(self):
        dana = make_user("dana")
        client_for(dana).post("/api/v1/nests/join/", {"invite_code": self.nest.invite_code}, format="json")
        self.assertEqual(self.verbs(self.ali), ["member.joined"])
        self.assertEqual(self.verbs(dana), [])

    def test_nudge_rules(self):
        client_for(self.ali).post(
            f"{self.url}/expenses/", expense(self.nest, self.ali, [self.ali, self.berk]), format="json"
        )
        remind = lambda actor, user: client_for(actor).post(f"{self.url}/remind/", {"user": user.id}, format="json")  # noqa: E731
        self.assertEqual(remind(self.berk, self.ali).status_code, 400)  # Ali owes Berk nothing
        self.assertEqual(remind(self.ali, self.can).status_code, 400)  # Can owes nothing
        self.assertEqual(remind(self.ali, self.berk).status_code, 204)
        self.assertEqual(remind(self.ali, self.berk).status_code, 400)  # once a day
        note = Notification.objects.get(user=self.berk, verb="reminder.nudge")
        self.assertEqual(note.data["amount"], "150.00")

    def test_weekly_reminder_reaches_debtors_only(self):
        client_for(self.ali).post(
            f"{self.url}/expenses/", expense(self.nest, self.ali, [self.ali, self.berk]), format="json"
        )
        weekly_debt_reminders()
        self.assertIn("reminder.weekly", self.verbs(self.berk))
        self.assertNotIn("reminder.weekly", self.verbs(self.ali))

    def test_channels_receive_new_notifications(self):
        seen = []
        register(lambda notes: seen.extend(n.verb for n in notes))
        try:
            with self.captureOnCommitCallbacks(execute=True):
                client_for(self.ali).post(
                    f"{self.url}/expenses/", expense(self.nest, self.ali, [self.ali, self.berk]), format="json"
                )
        finally:
            CHANNELS.pop()
        self.assertEqual(seen, ["expense.created"])
