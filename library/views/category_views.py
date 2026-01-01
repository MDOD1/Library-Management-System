from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny, IsAdminUser
from django.db.models import Count
from library.serializers import CategorySerializer
from library.models import Category


class CategoryViewSet(ModelViewSet):
    serializer_class = CategorySerializer

    def get_queryset(self):
        queryset = Category.objects

        if self.action in ["list", "retrieve"]:
            return (
                queryset.prefetch_related("books")
                .annotate(
                    total_books=Count("books"),
                )
                .all()
            )

        return queryset.all()

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return [IsAdminUser()]
