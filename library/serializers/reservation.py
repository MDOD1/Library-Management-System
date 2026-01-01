from django.db import transaction
from rest_framework import serializers
from library.models import Reservation, Reader, Loan
from .book_serializers import BookSimpleSerializer
from .reader_serializers import ReaderSimpleSerializer


class ReservationSerializer(serializers.ModelSerializer):
    reader = ReaderSimpleSerializer()
    book = BookSimpleSerializer()

    class Meta:
        model = Reservation
        fields = ["id", "reader", "book", "reserve_date", "ready_date", "status"]


class ReservationCreateSerializer(serializers.ModelSerializer):
    reader = serializers.PrimaryKeyRelatedField(
        queryset=Reader.objects.select_related("membership").all()
    )

    class Meta:
        model = Reservation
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

        if book.has_copies_for_loan():
            raise serializers.ValidationError(
                {"detail": "There are available copies to loan."},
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


class ReservationCancelSerializer(serializers.Serializer):
    def validate(self, data):
        if not self.instance.is_active():
            raise serializers.ValidationError(
                {"detail": "Only pending or ready reservations can be canceled."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        reservation: Reservation = self.instance
        old_status = reservation.status

        reservation.cancel()

        if old_status == Reservation.ReservationStatus.READY:
            oldest_pending_reservation = (
                Reservation.objects.filter(
                    book_id=reservation.book.id,
                    status=Reservation.ReservationStatus.PENDING,
                )
                .order_by("reserve_date")
                .first()
            )

            if oldest_pending_reservation:
                oldest_pending_reservation.ready()
            else:
                reservation.book.increment_loan_quantity()

        return reservation


class ReservationAcceptSerializer(serializers.Serializer):
    def validate(self, data):
        if self.instance.status != Reservation.ReservationStatus.READY:
            raise serializers.ValidationError(
                {"detail": "Only ready reservations can be accepted."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        reservation: Reservation = self.instance

        reservation.accept()

        Loan.objects.create(reader=reservation.reader, book=reservation.book)

        return reservation
