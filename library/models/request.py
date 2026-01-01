from django.db import models
from library.validators import validate_isbn10, validate_isbn13


class Request(models.Model):
    class RequestStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        REJECTED = "rejected", "Rejected"
        ACCEPTED = "accepted", "Accepted"

    reader = models.ForeignKey(
        "Reader",
        on_delete=models.CASCADE,
        related_name="requests",
    )
    title = models.CharField(max_length=255)
    isbn10 = models.CharField(
        max_length=10,
        validators=[validate_isbn10],
        blank=True,
        null=True,
    )
    isbn13 = models.CharField(
        max_length=13,
        validators=[validate_isbn13],
        blank=True,
        null=True,
    )
    description = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
    )


class Vote(models.Model):
    reader = models.ForeignKey(
        "Reader",
        on_delete=models.CASCADE,
        related_name="votes",
    )
    request = models.ForeignKey(
        Request,
        on_delete=models.CASCADE,
        related_name="votes",
    )

    class Meta:
        unique_together = [
            ["reader", "request"],
        ]
