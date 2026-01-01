from django.db import models


class Review(models.Model):
    book = models.ForeignKey(
        "Book",
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    reader = models.ForeignKey(
        "Reader",
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    description = models.TextField()
    date = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = [
            ["reader", "book"],
        ]
