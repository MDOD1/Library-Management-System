from django.db import models
from django.core.validators import MinValueValidator


class Membership(models.Model):
    name = models.CharField(max_length=30, unique=True)
    max_loans = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    max_loan_duration = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)]
    )
    fine_rate = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    cancel_expiration_limit = models.PositiveSmallIntegerField()
    default = models.BooleanField(default=False)

    def __str__(self):
        return self.name
