"""Access to the user directory endpoints, without a database (querysets are replaced by lists)."""

from unittest import mock

from django.test import SimpleTestCase
from rest_framework.test import APIClient

from user.enums import UserRoleChoices
from user.models import User
from user.views import CaregiveApiView, PatientApiView

PATIENT = User(id=1, email="patient@example.com", full_name="Patient", role=UserRoleChoices.PATIENT)
OTHER_PATIENT = User(id=2, email="other.patient@example.com", full_name="Other", role=UserRoleChoices.PATIENT)
CAREGIVER = User(
    id=3, email="caregiver@example.com", full_name="Caregiver", role=UserRoleChoices.CAREGIVER, is_staff=True
)


def client_for(user):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user=user)
    return client


class UserDirectoryAccessTests(SimpleTestCase):
    def setUp(self):
        patches = [
            mock.patch.object(PatientApiView, "queryset", [PATIENT, OTHER_PATIENT]),
            mock.patch.object(CaregiveApiView, "queryset", [CAREGIVER]),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_patient_gets_403_on_patient_list(self):
        response = client_for(PATIENT).get("/users/patients/")
        self.assertEqual(response.status_code, 403)
        self.assertNotIn(OTHER_PATIENT.email, str(response.data))

    def test_caregiver_lists_patients(self):
        response = client_for(CAREGIVER).get("/users/patients/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["email"] for item in response.data], [PATIENT.email, OTHER_PATIENT.email])

    def test_anonymous_gets_401_on_patient_list(self):
        response = client_for(None).get("/users/patients/")
        self.assertEqual(response.status_code, 401)

    def test_caregiver_list_stays_available(self):
        for name, user in [("patient", PATIENT), ("caregiver", CAREGIVER)]:
            with self.subTest(user=name):
                response = client_for(user).get("/users/caregivers/")
                self.assertEqual(response.status_code, 200)
                self.assertEqual([item["id"] for item in response.data], [CAREGIVER.id])
