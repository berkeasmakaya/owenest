from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

iban_validator = RegexValidator(
    regex=r"^[A-Z]{2}\d{2}[A-Z0-9]{10,30}$",
    message="IBAN must be letters and digits without spaces, e.g. TR...",
)


class User(AbstractUser):
    display_name = models.CharField(max_length=60, blank=True)
    iban = models.CharField(max_length=34, blank=True, validators=[iban_validator])
    iban_holder = models.CharField(max_length=80, blank=True)

    @property
    def label(self):
        return self.display_name or self.username

    def save(self, *args, **kwargs):
        self.iban = self.iban.replace(" ", "").upper()
        super().save(*args, **kwargs)
