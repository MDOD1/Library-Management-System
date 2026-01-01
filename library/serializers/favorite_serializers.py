from rest_framework import serializers
from library.models import Favorite, Reader


class FavoriteCreateSerializer(serializers.Serializer):
    def save(self, **kwargs):
        user_id = self.context.get("user_id")
        book_id = self.context.get("book_id")

        reader = Reader.objects.only("id").filter(user_id=user_id).first()

        favorite, _ = Favorite.objects.get_or_create(
            reader_id=reader.id, book_id=book_id
        )

        return favorite
