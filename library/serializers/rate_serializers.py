from rest_framework import serializers
from library.models import Rate, Reader


class RateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rate
        fields = ["id", "rate_value"]

    def create(self, validated_data):
        user_id = self.context.get("user_id")
        book_id = self.context.get("book_id")

        reader = Reader.objects.only("id").filter(user_id=user_id).first()

        rate, _ = Rate.objects.update_or_create(
            reader_id=reader.id,
            book_id=book_id,
            defaults=validated_data,
        )

        return rate
