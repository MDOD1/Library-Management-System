from django.db.models import Count
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from library.serializers import MembershipSerializer
from library.models import Membership, Reader


class MembershipViewSet(ModelViewSet):
    queryset = Membership.objects.annotate(
        total_members=Count("readers"),
    ).all()
    serializer_class = MembershipSerializer
    permission_classes = [IsAdminUser]

    def destroy(self, request, *args, **kwargs):
        membership = self.get_object()

        if membership.default:
            return Response(
                {
                    "detail": "The default membership cannot be deleted. Only updates are allowed."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Reader.objects.filter(membership=membership).count() > 0:
            return Response(
                {
                    "detail": "Membership cannot be deleted because it is associated with some readers."
                },
                status=status.HTTP_405_METHOD_NOT_ALLOWED,
            )

        self.perform_destroy(membership)

        return Response(status=status.HTTP_204_NO_CONTENT)
