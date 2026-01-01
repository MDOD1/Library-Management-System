from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from library.serializers import FineSerializer, FinePaySerializer
from library.models import Fine


class FineViewSet(ModelViewSet):
    http_method_names = ["head", "options", "get", "post", "delete"]
    serializer_class = FineSerializer

    def get_queryset(self):
        queryset = Fine.objects.select_related(
            "loan__reader__user", "loan__book", "loan__reader__membership"
        ).all()

        user = self.request.user
        if not user.is_staff:
            queryset = queryset.filter(loan__reader__user=user)

        return queryset

    def get_permissions(self):
        if self.action == "destroy":
            return [IsAdminUser()]

        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        fine = self.get_object()

        if not fine.payment_date:
            return Response(
                {"detail": "Unpaid fines cannot be deleted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        self.perform_destroy(fine)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["POST"],
    )
    def pay(self, request, pk=None):
        fine = self.get_object()

        serializer = FinePaySerializer(fine, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)
