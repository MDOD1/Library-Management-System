from rest_framework import serializers
from library.models import Membership


class MembershipSerializer(serializers.ModelSerializer):
    default = serializers.BooleanField(read_only=True)
    total_members = serializers.IntegerField(read_only=True)

    class Meta:
        model = Membership
        fields = [
            "id",
            "name",
            "max_loans",
            "max_loan_duration",
            "fine_rate",
            "cancel_expiration_limit",
            "total_members",
            "default",
        ]


class MembershipSimpleSerializer(MembershipSerializer):
    class Meta(MembershipSerializer.Meta):
        fields = [
            "id",
            "name",
        ]
