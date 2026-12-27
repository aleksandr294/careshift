from datetime import timedelta
from types import SimpleNamespace

import pytest
from rest_framework.exceptions import ValidationError

from duty.serializers import DutySerializer
from user.enums import UserRoleChoices
from user.models import User
from user.serializers import UserSerializer
from visit import constants
from visit.serializers import CreateUpdateVisitSerializer


def test_user_serializer_exposes_only_public_fields():
    assert tuple(UserSerializer().fields) == ("id", "email", "full_name")


def test_duty_serializer_fields():
    assert tuple(DutySerializer().fields) == ("id", "name", "duration")


def test_visit_rejects_too_many_duties():
    serializer = CreateUpdateVisitSerializer()
    with pytest.raises(ValidationError) as exc:
        serializer.validate_duties([object()] * (constants.MAX_DUTIES + 1))
    assert constants.ERROR_DUTY_COUNT in str(exc.value)


def test_visit_accepts_allowed_duties_count():
    duties = [object()] * constants.MAX_DUTIES
    assert CreateUpdateVisitSerializer().validate_duties(duties) == duties


@pytest.mark.parametrize(
    "user",
    [
        User(role=UserRoleChoices.CAREGIVER, is_staff=True),
        User(role=UserRoleChoices.CAREGIVER, is_staff=False),
        User(role=UserRoleChoices.ADMIN, is_staff=True, is_superuser=True),
        User(role=UserRoleChoices.ADMIN, is_staff=False),
        User(role="nurse"),
        User(role=""),
    ],
    ids=["staff_caregiver", "caregiver", "admin", "non_staff_admin", "unknown", "empty"],
)
def test_visit_rejects_non_patient_role_as_patient(user):
    with pytest.raises(ValidationError) as exc:
        CreateUpdateVisitSerializer().validate_patient(user)
    assert constants.ERROR_PATIENT in str(exc.value)


@pytest.mark.parametrize("is_staff", [False, True])
def test_visit_accepts_patient_role_as_patient(is_staff):
    patient = User(role=UserRoleChoices.PATIENT, is_staff=is_staff)
    assert CreateUpdateVisitSerializer().validate_patient(patient) is patient


def test_visit_validate_computes_end_time():
    from django.utils import timezone

    start = timezone.now()
    duties = [SimpleNamespace(duration=timedelta(minutes=10)), SimpleNamespace(duration=timedelta(minutes=20))]
    serializer = CreateUpdateVisitSerializer(context={"extra_data": {"user": "caregiver"}})
    attrs = serializer.validate({"start_date_time": start, "duties": duties})
    assert attrs["end_date_time"] == start + timedelta(minutes=30)
    assert attrs["caregiver"] == "caregiver"
