from rest_framework.viewsets import GenericViewSet
from rest_framework.mixins import (
    CreateModelMixin,
    ListModelMixin,
    RetrieveModelMixin,
    DestroyModelMixin,
)
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from library.serializers import (
    OrderSerializer,
    OrderCreateSerializer,
    OrderCompleteSerializer,
    OrderCancelSerializer,
)
from library.models import Order


class OrderViewSet(
    CreateModelMixin,
    ListModelMixin,
    RetrieveModelMixin,
    DestroyModelMixin,
    GenericViewSet,
):
    def get_permissions(self):
        if self.action in ["destroy", "complete"]:
            return [IsAdminUser()]

        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = (
            Order.objects.prefetch_related("items__book")
            .select_related("reader__membership", "reader__user")
            .all()
        )

        user = self.request.user
        if not user.is_staff:
            queryset = queryset.filter(reader__user=user)

        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return OrderCreateSerializer

        return OrderSerializer

    def get_serializer_context(self):
        return {"user": self.request.user}

    def destroy(self, request, *args, **kwargs):
        order = self.get_object()

        if order.status == Order.OrderStatus.PENDING:
            return Response(
                {"detail": "You cannot delete this order."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        self.perform_destroy(order)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"])
    def cancel(self, request, pk=None):
        order = self.get_object()

        serializer = OrderCancelSerializer(instance=order, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )

    @action(detail=True, methods=["POST"])
    def complete(self, request, pk=None):
        order = self.get_object()

        serializer = OrderCompleteSerializer(instance=order, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )
