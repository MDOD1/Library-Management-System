from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny, IsAdminUser
from django.db.models import Count
from library.serializers import AuthorSerializer
from library.models import Author


class AuthorViewSet(ModelViewSet):
    queryset = Author.objects.annotate(total_books=Count("books")).all()
    serializer_class = AuthorSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return [IsAdminUser()]
