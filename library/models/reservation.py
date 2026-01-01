from django.db import models
from django.utils import timezone


class Reservation(models.Model):
    class ReservationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        READY = "ready", "Ready"
        EXPIRED = "expired", "Expired"
        DONE = "done", "Done"
        CANCELLED = "cancelled", "Cancelled"

    book = models.ForeignKey(
        "Book",
        on_delete=models.PROTECT,
        related_name="reservations",
    )
    reader = models.ForeignKey(
        "Reader",
        on_delete=models.CASCADE,
        related_name="reservations",
    )

    reserve_date = models.DateTimeField(auto_now_add=True)
    ready_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=ReservationStatus.choices,
        default=ReservationStatus.PENDING,
    )

    def ready(self):
        self.status = self.ReservationStatus.READY
        self.ready_date = timezone.now()

        self.save(update_fields=["status", "ready_date"])

    def cancel(self):
        self.status = self.ReservationStatus.CANCELLED
        self.save(update_fields=["status"])

    def accept(self):
        self.status = self.ReservationStatus.DONE
        self.save(update_fields=["status"])

    def is_active(self):
        return self.status in [
            self.ReservationStatus.PENDING,
            self.ReservationStatus.READY,
        ]
