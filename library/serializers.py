from django.db import transaction
from django.contrib.auth import get_user_model
from rest_framework import serializers
from core.serializers import UserCreateSerializer, UserUpdateSerializer
from .models import Membership, Reader, Employee, Category, Author

User = get_user_model()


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


class MembershipSimpleSerializer(MembershipSerializer):
    class Meta(MembershipSerializer.Meta):
        fields = [
            "id",
            "name",
        ]


class ReaderSerializer(serializers.ModelSerializer):
    user = UserCreateSerializer()
    membership = MembershipSimpleSerializer(read_only=True)

    class Meta:
        model = Reader
        fields = ["id", "user", "membership", "wallet"]
        read_only_fields = ["wallet"]

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop("user")
        user = User.objects.create_user(**user_data)

        default_membership = Membership.objects.filter(default=True).first()

        if not default_membership:
            raise serializers.ValidationError("No default membership is configured.")

        return Reader.objects.create(
            user=user, membership=default_membership, **validated_data
        )


class ReaderUpdateSerializer(serializers.ModelSerializer):
    user = UserUpdateSerializer()

    class Meta:
        model = Reader
        fields = ["id", "user", "wallet", "membership"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")

        if request and not request.user.is_staff:
            fields["wallet"].read_only = True
            fields["membership"].read_only = True

        return fields

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})

        if user_data:
            UserUpdateSerializer().update(instance.user, user_data)

        return super().update(instance, validated_data)


class EmployeeSerializer(serializers.ModelSerializer):
    user = UserCreateSerializer()

    class Meta:
        model = Employee
        fields = ["id", "first_name", "last_name", "user"]

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop("user")
        user = User.objects.create_user(**user_data)

        return Employee.objects.create(user=user, **validated_data)


class EmployeeUpdateSerializer(serializers.ModelSerializer):
    user = UserUpdateSerializer()

    class Meta:
        model = Employee
        fields = ["id", "first_name", "last_name", "user"]

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})

        if user_data:
            UserUpdateSerializer().update(instance.user, user_data)

        return super().update(instance, validated_data)


class CategorySerializer(serializers.ModelSerializer):
    total_items = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "total_items"]


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ["id", "first_name", "last_name", "bio", "image"]
