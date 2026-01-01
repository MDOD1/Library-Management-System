from django.db import models
from django.core.validators import MinValueValidator


class Fine(models.Model):
    loan = models.OneToOneField(
        "Loan",
        on_delete=models.CASCADE,
    )
    amount = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    payment_date = models.DateTimeField(null=True, blank=True)
