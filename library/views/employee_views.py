from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from library.serializers import EmployeeSerializer, EmployeeUpdateSerializer
from library.models import Employee


class EmployeeViewSet(ModelViewSet):
    queryset = Employee.objects.all()
    permission_classes = [IsAdminUser]

    def get_serializer_class(self):
        if self.action in ["update", "partial_update"]:
            return EmployeeUpdateSerializer

        return EmployeeSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        employee = self.get_object()

        serializer = EmployeeUpdateSerializer(
            employee,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        employee = serializer.save()

        serializer = EmployeeSerializer(employee)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        employee = self.get_object()
        employee.user.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)
