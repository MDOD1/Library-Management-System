from django.db import models
from django.utils import timezone
from datetime import timedelta


class Loan(models.Model):
    class LoanStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CHECKED_OUT = "checked out", "Checked out"
        CHECKED_IN = "checked in", "Checked in"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    book = models.ForeignKey(
        "Book",
        on_delete=models.PROTECT,
        related_name="loans",
    )
    reader = models.ForeignKey(
        "Reader",
        on_delete=models.CASCADE,
        related_name="loans",
    )

    register_date = models.DateField(auto_now_add=True)
    check_out_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    check_in_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=LoanStatus.choices,
        default=LoanStatus.PENDING,
    )

    def cancel(self):
        self.status = self.LoanStatus.CANCELLED
        self.save(update_fields=["status"])

    def check_out(self):
        self.status = self.LoanStatus.CHECKED_OUT
        self.check_out_date = timezone.now().date()

        self.due_date = self.check_out_date + timedelta(
            days=self.reader.membership.max_loan_duration
        )

        self.save(update_fields=["status", "check_out_date", "due_date"])

    def check_in(self):
        self.status = self.LoanStatus.CHECKED_IN
        self.check_in_date = timezone.now().date()

        self.save(update_fields=["status", "check_in_date"])

    def is_overdue(self):
        return self.check_in_date and self.check_in_date > self.due_date

    def is_active(self):
        return self.status in [self.LoanStatus.CHECKED_OUT, self.LoanStatus.PENDING]
