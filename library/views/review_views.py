from rest_framework.viewsets import ModelViewSet
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from library.permissions import IsOwner
from library.models import Review, Book
from library.serializers import ReviewSerializer


class ReviewViewSet(ModelViewSet):
    serializer_class = ReviewSerializer

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        if self.action == "create":
            return [IsAuthenticated()]

        return [IsOwner()]

    def check_parent_object(self):
        if hasattr(self, "_parent_checked"):
            return

        if not Book.objects.filter(pk=self.kwargs["book_pk"]).exists():
            raise NotFound("No Book matches the given query.")

        self._parent_checked = True

    def get_serializer_context(self):
        return {
            "book_id": self.kwargs["book_pk"],
            "user_id": self.request.user.id,
        }

    def get_queryset(self):
        if not self.kwargs.get("pk"):
            self.check_parent_object()

        return (
            Review.objects.select_related("reader__user", "reader__membership")
            .filter(book_id=self.kwargs["book_pk"])
            .all()
        )

    def perform_create(self, serializer):
        self.check_parent_object()
        return super().perform_create(serializer)
