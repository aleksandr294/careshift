from datetime import timedelta
from types import SimpleNamespace

import pytest
from rest_framework.exceptions import ValidationError

from duty.serializers import DutySerializer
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


def test_visit_rejects_staff_as_patient():
    with pytest.raises(ValidationError):
        CreateUpdateVisitSerializer().validate_patient(SimpleNamespace(is_staff=True))


def test_visit_validate_computes_end_time():
    from django.utils import timezone

    start = timezone.now()
    duties = [SimpleNamespace(duration=timedelta(minutes=10)), SimpleNamespace(duration=timedelta(minutes=20))]
    serializer = CreateUpdateVisitSerializer(context={"extra_data": {"user": "caregiver"}})
    attrs = serializer.validate({"start_date_time": start, "duties": duties})
    assert attrs["end_date_time"] == start + timedelta(minutes=30)
    assert attrs["caregiver"] == "caregiver"
