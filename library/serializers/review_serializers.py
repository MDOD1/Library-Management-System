from rest_framework import serializers
from library.models import Review, Reader
from .reader_serializers import ReaderSimpleSerializer


class ReviewSerializer(serializers.ModelSerializer):
    reader = ReaderSimpleSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ["id", "reader", "description", "date"]

    def create(self, validated_data):
        user_id = self.context["user_id"]
        book_id = self.context["book_id"]

        reader = Reader.objects.only("id").filter(user_id=user_id).first()

        if not reader:
            raise serializers.ValidationError({"detail": "Reader does not exist!"})

        review, _ = Review.objects.update_or_create(
            reader_id=reader.id,
            book_id=book_id,
            defaults=validated_data,
        )

        return review
