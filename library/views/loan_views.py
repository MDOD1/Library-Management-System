from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from library.serializers import (
    LoanSerializer,
    LoanCreateSerializer,
    LoanUpdateSerializer,
    LoanCheckOutSerializer,
    LoanCheckInSerializer,
    LoanCancelSerializer,
)
from library.models import Loan


class LoanViewSet(ModelViewSet):
    http_method_names = ["head", "options", "get", "post", "put", "delete"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Loan.objects.select_related("book").all()
        user = self.request.user

        if not user.is_staff:
            queryset = queryset.filter(reader__user=user)

        if self.action == "cancel":
            return queryset

        queryset = queryset.select_related(
            "reader__membership",
        )

        if self.action in ["check_out", "check_in"]:
            return queryset

        queryset = queryset.select_related("reader__user")

        return queryset

    def get_permissions(self):
        if self.action in ["update", "destroy"]:
            return [IsAdminUser()]

        return super().get_permissions()

    def get_serializer_context(self):
        return {"user": self.request.user}

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return LoanSerializer
        if self.action in ["update"]:
            return LoanUpdateSerializer

        return LoanCreateSerializer

    def destroy(self, request, *args, **kwargs):
        loan = self.get_object()

        if loan.is_active():
            return Response(
                {"detail": "This loan is active."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        loan = self.get_object()

        serializer = LoanCancelSerializer(loan, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAdminUser])
    def check_out(self, request, pk=None):
        loan = self.get_object()

        serializer = LoanCheckOutSerializer(loan, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAdminUser])
    def check_in(self, request, pk=None):
        loan = self.get_object()

        serializer = LoanCheckInSerializer(loan, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)
