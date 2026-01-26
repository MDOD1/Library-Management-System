from django.db import transaction
from django.utils import timezone
from celery import shared_task
from .models import Loan, Reservation, Book
from datetime import timedelta


def update_reservation_and_book(book: Book):
    reservation = (
        Reservation.objects.filter(
            book=book, status=Reservation.ReservationStatus.PENDING
        )
        .order_by("reserve_date")
        .first()
    )

    if reservation:
        reservation.ready()
    else:
        book.increment_loan_quantity()


@shared_task
def expire_old_pending_loans():
    cutoff = timezone.now() - timedelta(days=2)

    old_loans = (
        Loan.objects.select_related("book")
        .only("id", "book")
        .filter(status=Loan.LoanStatus.PENDING, register_date__lt=cutoff)
    )
    with transaction.atomic():
        old_loans.update(status=Loan.LoanStatus.EXPIRED)

        for loan in old_loans:
            update_reservation_and_book(loan.book)


@shared_task
def expire_old_ready_reservations():
    cutoff = timezone.now() - timedelta(days=2)

    old_ready_reservations = (
        Reservation.objects.select_related("book")
        .only("id", "book")
        .filter(status=Reservation.ReservationStatus.READY, ready_date__lt=cutoff)
    )

    with transaction.atomic():
        old_ready_reservations.update(status=Reservation.ReservationStatus.EXPIRED)

        for reservation in old_ready_reservations:
            update_reservation_and_book(reservation.book)
