from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from library.models import Fine
from .loan_serializers import LoanSerializer


class FineSerializer(serializers.ModelSerializer):
    loan = LoanSerializer()

    class Meta:
        model = Fine
        fields = ["id", "amount", "payment_date", "loan"]


class FinePaySerializer(serializers.Serializer):
    def validate(self, data):
        fine: Fine = self.instance

        if fine.payment_date:
            raise serializers.ValidationError(
                {"detail": "This fine has already been paid."}
            )

        reader = fine.loan.reader

        if reader.wallet < fine.amount:
            raise serializers.ValidationError(
                {"detail": "This reader does not have enough credit."}
            )

        return data

    @transaction.atomic
    def save(self, **kwargs):
        fine: Fine = self.instance
        reader = fine.loan.reader

        reader.wallet -= fine.amount
        reader.save(update_fields=["wallet"])

        fine.payment_date = timezone.now()
        fine.save(update_fields=["payment_date"])

        return fine
