from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from library.serializers import (
    ReservationSerializer,
    ReservationCreateSerializer,
    ReservationAcceptSerializer,
    ReservationCancelSerializer,
)
from library.models import Reservation


class ReservationViewSet(ModelViewSet):
    http_method_names = ["head", "options", "get", "post", "delete"]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = (
            Reservation.objects.select_related("book")
            .select_related("reader__membership", "reader__user")
            .all()
        )

        user = self.request.user

        if not user.is_staff:
            queryset = queryset.filter(reader__user=user)

        return queryset

    def get_serializer_class(self):
        if self.action == "create":
            return ReservationCreateSerializer

        return ReservationSerializer

    def get_serializer_context(self):
        return {"user": self.request.user}

    def destroy(self, request, *args, **kwargs):
        reservation = self.get_object()

        if reservation.is_active():
            return Response(
                {"detail": "This reservation is active."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        self.perform_destroy(reservation)

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        reservation = self.get_object()

        serializer = ReservationCancelSerializer(reservation, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated])
    def accept(self, request, pk=None):
        reservation = self.get_object()

        serializer = ReservationAcceptSerializer(reservation, data={})
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(status=status.HTTP_204_NO_CONTENT)
