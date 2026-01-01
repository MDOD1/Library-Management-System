from rest_framework import serializers
from library.models import Category


class CategorySerializer(serializers.ModelSerializer):
    total_books = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ["id", "name", "total_books"]
