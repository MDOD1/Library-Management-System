from django.db import transaction
from rest_framework import serializers
from library.models import Loan, Reader, Book, Reservation, Fine
from .reader_serializers import ReaderSimpleSerializer
from .book_serializers import BookSimpleSerializer


class LoanSerializer(serializers.ModelSerializer):
    reader = ReaderSimpleSerializer()
    book = BookSimpleSerializer()

    class Meta:
        model = Loan
        fields = [
            "id",
            "reader",
            "book",
            "register_date",
            "check_out_date",
            "due_date",
            "check_in_date",
            "status",
        ]


class LoanCreateSerializer(serializers.ModelSerializer):
    reader = serializers.PrimaryKeyRelatedField(
        queryset=Reader.objects.select_related("membership").all()
    )

    class Meta:
        model = Loan
        fields = ["id", "reader", "book"]

    def get_fields(self):
        fields = super().get_fields()
        user = self.context.get("user")

        if not user.is_staff:
            fields["reader"].read_only = True

        return fields

    def validate(self, data):
        reader = data.get("reader")
        book = data["book"]

        if not reader:
            reader = Reader.objects.select_related("membership").get(
                user=self.context["user"],
            )

            data["reader"] = reader

        if not book.has_copies_for_loan():
            raise serializers.ValidationError(
                {"detail": "There is no copy to loan."},
            )

        if reader.has_unpaid_fines():
            raise serializers.ValidationError(
                {"detail": "This reader has fines that must be paid first."}
            )

        if reader.has_active_loan_for_book(book):
            raise serializers.ValidationError(
                {"detail": "This reader has already an active loan for this book."}
            )

        if reader.has_active_reservation_for_book(book):
            raise serializers.ValidationError(
                {
                    "detail": "This reader has already an active reservation for this book."
                }
            )

        if reader.exceeds_loans_limit():
            raise serializers.ValidationError(
                {
                    "detail": "This reader has reached the max number of active loans and reservations."
                },
            )

        return data

    @transaction.atomic
    def create(self, validated_data):
        book: Book = validated_data["book"]

        book.decrement_loan_quantity()

        return super().create(validated_data)


class LoanUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Loan
        fields = ["due_date"]

    def validate_due_date(self, due_date):
        if not due_date:
            raise serializers.ValidationError("This field is required.")

        if self.instance.due_date and due_date < self.instance.due_date:
            raise serializers.ValidationError(
                "The new due date should be greater than the current due date."
            )

        return due_date

    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.CHECKED_OUT:
            raise serializers.ValidationError(
                {"detail": "The loan should be checked out."}
            )

        return data


class LoanCancelSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending loans can be canceled."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        loan: Loan = self.instance

        loan.cancel()

        reservation = (
            Reservation.objects.filter(
                book_id=loan.book.id,
                status=Reservation.ReservationStatus.PENDING,
            )
            .order_by("reserve_date")
            .first()
        )

        if reservation:
            reservation.ready()
        else:
            loan.book.increment_loan_quantity()

        return loan


class LoanCheckOutSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.PENDING:
            raise serializers.ValidationError(
                {"detail": "Only pending loans can be checked out."}
            )

        return data

    def save(self, **kwargs):
        loan: Loan = self.instance

        loan.check_out()

        return loan


class LoanCheckInSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Loan.LoanStatus.CHECKED_OUT:
            raise serializers.ValidationError(
                {"detail": "Only checked out loans can be checked in."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        loan: Loan = self.instance

        loan.check_in()

        if loan.is_overdue():
            fine_amount = (
                loan.check_in_date - loan.due_date
            ).days * loan.reader.membership.fine_rate

            Fine.objects.create(loan=loan, amount=fine_amount)

        reservation = (
            Reservation.objects.filter(
                book_id=loan.book.id,
                status=Reservation.ReservationStatus.PENDING,
            )
            .order_by("reserve_date")
            .first()
        )

        if reservation:
            reservation.ready()
        else:
            loan.book.increment_loan_quantity()

        return loan
