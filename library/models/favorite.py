from django.db import models


class Favorite(models.Model):
    book = models.ForeignKey(
        "Book",
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    reader = models.ForeignKey(
        "Reader",
        on_delete=models.CASCADE,
        related_name="favorites",
    )

    class Meta:
        unique_together = [
            ["reader", "book"],
        ]
