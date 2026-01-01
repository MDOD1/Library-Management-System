from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count
from library.serializers import (
    RequestSerializer,
    RequestUpdateSerializer,
    RequestUpdateStatusSerializer,
    RequestVoteSerializer,
)
from library.models import Request, Vote


class RequestViewSet(ModelViewSet):
    def get_queryset(self):
        queryset = Request.objects.annotate(total_votes=Count("votes")).all()

        user = self.request.user

        if not user.is_staff and self.action in ["destory", "update", "partial_update"]:
            queryset = queryset.filter(reader__user=user)

        return queryset

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            return [AllowAny()]

        return [IsAuthenticated()]

    def get_serializer_class(self):
        user = self.request.user

        if user.is_staff and self.action == "update":
            return RequestUpdateStatusSerializer
        if self.action in ["update", "partial_update"]:
            return RequestUpdateSerializer

        return RequestSerializer

    def get_serializer_context(self):
        return {"user": self.request.user}

    @action(detail=True, methods=["POST"])
    def vote(self, request, pk=None):
        book_request = self.get_object()

        serializer = RequestVoteSerializer(
            instance=book_request, data={}, context=self.get_serializer_context()
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )

    @vote.mapping.delete
    def unvote(self, request, pk=None):
        book_request = self.get_object()

        Vote.objects.filter(
            request=book_request, reader__user=self.request.user
        ).delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )
