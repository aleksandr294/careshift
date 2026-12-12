from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import GenericViewSet

from user.enums import UserRoleChoices
from user.models import User
from user.serializers import UserSerializer


class PatientApiView(ListAPIView, GenericViewSet):
    queryset = User.objects.filter(role=UserRoleChoices.PATIENT)
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]


class CaregiveApiView(ListAPIView, GenericViewSet):
    queryset = User.objects.filter(role=UserRoleChoices.CAREGIVER)
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
