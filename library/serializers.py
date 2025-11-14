from rest_framework import serializers
from .models import Membership


class MembershipSerializer(serializers.ModelSerializer):
    default = serializers.BooleanField(read_only=True)

    class Meta:
        model = Membership
        fields = [
            "id",
            "name",
            "max_loans",
            "max_loan_duration",
            "fine_rate",
            "cancel_expiration_limit",
            "default",
        ]
