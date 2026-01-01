from django.db import transaction
from django.contrib.auth import get_user_model
from rest_framework import serializers
from core.serializers import UserCreateSerializer, UserUpdateSerializer
from library.models import Employee


User = get_user_model()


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
