from rest_framework import serializers
from library.models import Author


class AuthorSerializer(serializers.ModelSerializer):
    total_books = serializers.IntegerField(read_only=True)

    class Meta:
        model = Author
        fields = [
            "id",
            "first_name",
            "last_name",
            "bio",
            "image",
            "total_books",
        ]
