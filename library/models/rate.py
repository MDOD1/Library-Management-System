from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from library.validators import validate_rate_value_step


class Rate(models.Model):
    book = models.ForeignKey(
        "Book",
        on_delete=models.CASCADE,
        related_name="rates",
    )
    reader = models.ForeignKey(
        "Reader",
        on_delete=models.CASCADE,
        related_name="rates",
    )
    rate_value = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(5.0),
            validate_rate_value_step,
        ],
    )

    class Meta:
        unique_together = [
            ["reader", "book"],
        ]
