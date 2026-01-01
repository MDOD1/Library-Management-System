from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.hashers import check_password
from library.serializers import ReaderUpdateSerializer, ReaderSerializer
from library.models import Reader


class ReaderViewSet(ModelViewSet):
    queryset = Reader.objects.all()

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        elif self.action == "me":
            return [IsAuthenticated()]

        return [IsAdminUser()]

    def get_serializer_class(self):
        if self.action in ["update", "partial_update"]:
            return ReaderUpdateSerializer

        return ReaderSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        reader = self.get_object()

        serializer = ReaderUpdateSerializer(
            reader,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        reader = serializer.save()

        serializer = ReaderSerializer(reader)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        reader = self.get_object()
        reader.user.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["GET", "PATCH", "PUT", "DELETE"])
    def me(self, request):
        reader = Reader.objects.get(user_id=request.user.id)

        if request.method == "GET":
            serialize = ReaderSerializer(reader)

            return Response(serialize.data)
        elif request.method in ["PATCH", "PUT"]:
            partial = request.method == "PATCH"

            serializer = ReaderUpdateSerializer(
                reader,
                data=request.data,
                partial=partial,
                context={"request": self.request},
            )
            serializer.is_valid(raise_exception=True)
            reader = serializer.save()

            serializer = ReaderSerializer(reader)

            return Response(serializer.data, status=status.HTTP_200_OK)
        elif request.method == "DELETE":
            password = request.data.get("current_password")

            if not password:
                return Response(
                    {"current_password": "This field is required"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not check_password(password, request.user.password):
                return Response(
                    {"current_password": "Incorrect password"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            request.user.delete()

            return Response(
                status=status.HTTP_204_NO_CONTENT,
            )
