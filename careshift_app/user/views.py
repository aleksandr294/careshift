from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import GenericViewSet

from user.enums import UserRoleChoices
from user.models import User
from user.permissions import IsStaff
from user.serializers import UserSerializer


class PatientApiView(ListAPIView, GenericViewSet):
    queryset = User.objects.filter(role=UserRoleChoices.PATIENT)
    serializer_class = UserSerializer
    # Patient personal data is only for caregivers (staff), who need it to create visits.
    permission_classes = [IsStaff]


class CaregiveApiView(ListAPIView, GenericViewSet):
    queryset = User.objects.filter(role=UserRoleChoices.CAREGIVER)
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
