import calendar
from datetime import date

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.nests.models import Nest


def next_occurrence(day, after):
    """First date with this day-of-month strictly after `after`."""
    year, month = after.year, after.month
    if after.day >= day:
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


class RecurringExpense(models.Model):
    nest = models.ForeignKey(Nest, on_delete=models.CASCADE, related_name="recurring")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    title = models.CharField(max_length=120)
    # Same shape as the expense API input: amount, category, payers, split, note.
    template = models.JSONField()
    day_of_month = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(28)])
    next_run = models.DateField()
    active = models.BooleanField(default=True)
    last_error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["active", "next_run"])]

    def __str__(self):
        return f"{self.title} every {self.day_of_month}"
