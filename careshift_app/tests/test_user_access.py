"""Access to the user directory endpoints, without a database (querysets are replaced by lists)."""

from unittest import mock

import pytest
from rest_framework.test import APIClient

from user.enums import UserRoleChoices
from user.models import User
from user.views import CaregiveApiView, PatientApiView

PATIENT = User(id=1, email="patient@example.com", full_name="Patient", role=UserRoleChoices.PATIENT)
OTHER_PATIENT = User(id=2, email="other.patient@example.com", full_name="Other", role=UserRoleChoices.PATIENT)
CAREGIVER = User(
    id=3, email="caregiver@example.com", full_name="Caregiver", role=UserRoleChoices.CAREGIVER, is_staff=True
)


@pytest.fixture(autouse=True)
def fake_users():
    with (
        mock.patch.object(PatientApiView, "queryset", [PATIENT, OTHER_PATIENT]),
        mock.patch.object(CaregiveApiView, "queryset", [CAREGIVER]),
    ):
        yield


def client_for(user):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user=user)
    return client


def test_patient_gets_403_on_patient_list():
    response = client_for(PATIENT).get("/users/patients/")
    assert response.status_code == 403
    assert OTHER_PATIENT.email not in str(response.data)


def test_caregiver_lists_patients():
    response = client_for(CAREGIVER).get("/users/patients/")
    assert response.status_code == 200
    assert [item["email"] for item in response.data] == [PATIENT.email, OTHER_PATIENT.email]


def test_anonymous_gets_401_on_patient_list():
    response = client_for(None).get("/users/patients/")
    assert response.status_code == 401


@pytest.mark.parametrize("user", [PATIENT, CAREGIVER], ids=["patient", "caregiver"])
def test_caregiver_list_stays_available(user):
    response = client_for(user).get("/users/caregivers/")
    assert response.status_code == 200
    assert [item["id"] for item in response.data] == [CAREGIVER.id]
