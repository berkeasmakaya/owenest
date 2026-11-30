from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

from .validators import normalize_iban, validate_iban


class User(AbstractUser):
    email = models.EmailField(max_length=254)
    display_name = models.CharField(max_length=60, blank=True)
    iban = models.CharField(max_length=34, blank=True, validators=[validate_iban])
    iban_holder = models.CharField(max_length=80, blank=True)

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(Lower("username"), name="unique_username_ci"),
            models.UniqueConstraint(Lower("email"), name="unique_email_ci", condition=~models.Q(email="")),
        ]

    @property
    def label(self):
        return self.display_name or self.username

    def save(self, *args, **kwargs):
        self.iban = normalize_iban(self.iban)
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)
