from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from .reservation import Reservation
from .loan import Loan
from .fine import Fine


class Reader(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )
    membership = models.ForeignKey(
        "Membership",
        on_delete=models.PROTECT,
        related_name="readers",
    )
    wallet = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0),
        ],
    )

    def exceeds_loans_limit(self):
        total = (
            self.loans.filter(
                status__in=[
                    Loan.LoanStatus.PENDING,
                    Loan.LoanStatus.CHECKED_OUT,
                ]
            ).count()
            + self.reservations.filter(
                status__in=[
                    Reservation.ReservationStatus.PENDING,
                    Reservation.ReservationStatus.READY,
                ]
            ).count()
        )

        return total > self.membership.max_loans

    def has_active_loan_for_book(self, book):
        return self.loans.filter(
            book=book,
            status__in=[
                Loan.LoanStatus.PENDING,
                Loan.LoanStatus.CHECKED_OUT,
            ],
        ).exists()

    def has_active_reservation_for_book(self, book):
        return self.reservations.filter(
            book=book,
            status__in=[
                Reservation.ReservationStatus.PENDING,
                Reservation.ReservationStatus.READY,
            ],
        ).exists()

    def has_unpaid_fines(self):
        return Fine.objects.filter(
            loan__reader=self,
            payment_date__isnull=True,
        ).exists()
