from rest_framework import status
from rest_framework.viewsets import ModelViewSet
from rest_framework.response import Response
from django.db import IntegrityError
from .serializers import MembershipSerializer
from .models import Membership

# Create your views here.


class MembershipViewSet(ModelViewSet):
    queryset = Membership.objects.all()
    serializer_class = MembershipSerializer

    def destroy(self, request, *args, **kwargs):
        membership = self.get_object()

        if membership.default:
            return Response(
                {
                    "detail": "The default membership cannot be deleted. Only updates are allowed."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            self.perform_destroy(membership)
        except IntegrityError:
            return Response(
                {
                    "detail": "Cannot delete: membership has associated readers.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)
