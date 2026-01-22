from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.db.models import Prefetch, Avg, Exists, OuterRef
from library.serializers import (
    BookListSerializer,
    BookRetrieveSerializer,
    BookSerializer,
    FavoriteCreateSerializer,
    RateSerializer,
)
from library.models import Book, Review, Favorite


class BookViewSet(ModelViewSet):
    permission_classes = [IsAdminUser]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return super().get_permissions()

    def get_queryset(self):
        queryset = Book.objects.all()

        if self.action in ["favorite", "rate"]:
            return queryset

        queryset = (
            Book.objects.select_related("category")
            .prefetch_related("authors")
            .annotate(average_rating=Avg("rates__rate_value"))
        )

        if self.action == "retrieve":
            queryset = queryset.prefetch_related(
                Prefetch(
                    "reviews",
                    queryset=Review.objects.select_related(
                        "reader__user", "reader__membership"
                    ),
                )
            )

        user = self.request.user

        if user and user.is_authenticated:
            favorites = Favorite.objects.filter(reader__user=user, book=OuterRef("pk"))
            queryset = queryset.annotate(is_favorite=Exists(favorites))

        return queryset

    def get_serializer_class(self):
        if self.action == "list":
            return BookListSerializer
        if self.action == "retrieve":
            return BookRetrieveSerializer

        return BookSerializer

    @method_decorator(cache_page(60 * 15, key_prefix="book_list"))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def favorite(self, request, pk=None):
        self.get_object()

        serializer = FavoriteCreateSerializer(
            context={"user_id": self.request.user.id, "book_id": pk}
        )
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @favorite.mapping.delete
    def unfavorite(self, request, pk=None):
        Favorite.objects.filter(reader__user=request.user, book_id=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def rate(self, request, pk=None):
        self.get_object()

        serializer = RateSerializer(
            data=request.data,
            context={"user_id": self.request.user.id, "book_id": pk},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )
