from rest_framework import serializers
from library.models import Book, Author
from .author_serializer import AuthorSerializer
from .category_serializers import CategorySerializer
from .review_serializers import ReviewSerializer


class BookSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ["id", "title", "image", "price"]


class BookListSerializer(serializers.ModelSerializer):
    authors = AuthorSerializer(many=True)
    category = CategorySerializer()
    is_favorite = serializers.BooleanField(default=False)
    average_rating = serializers.DecimalField(max_digits=2, decimal_places=1)

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "description",
            "number_of_pages",
            "publisher",
            "publication_date",
            "category",
            "authors",
            "loan_quantity",
            "sell_quantity",
            "language",
            "isbn10",
            "isbn13",
            "edition",
            "image",
            "downloadable",
            "price",
            "average_rating",
            "is_favorite",
        ]


class BookRetrieveSerializer(BookListSerializer):
    reviews = ReviewSerializer(many=True)

    class Meta(BookListSerializer.Meta):
        model = Book
        fields = BookListSerializer.Meta.fields + ["reviews"]


class BookSerializer(serializers.ModelSerializer):
    authors = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Author.objects.all()
    )

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "description",
            "number_of_pages",
            "publisher",
            "publication_date",
            "category",
            "authors",
            "loan_quantity",
            "sell_quantity",
            "language",
            "isbn10",
            "isbn13",
            "edition",
            "image",
            "file",
            "downloadable",
            "price",
        ]

    def validate_authors(self, value):
        if not value:
            raise serializers.ValidationError("This field is required.")

        return value

    def validate(self, data):
        if not self.instance and not data.get("isbn13") and not data.get("isbn10"):
            raise serializers.ValidationError(
                {"detail": "you need to provide isnb13 or isbn10"},
            )

        return data
