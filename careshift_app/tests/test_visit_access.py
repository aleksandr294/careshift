"""Visit access tests: a user only reaches visits they take part in.

The suite runs without a database: the view queryset is replaced by an in-memory fake, so the real
``get_queryset``, permission and ``get_object`` code of ``VisitViewSet`` is exercised.
"""

from unittest import mock

from django.db import transaction
from django.test import SimpleTestCase
from rest_framework import serializers
from rest_framework.test import APIClient

from user.enums import UserRoleChoices
from user.models import User
from visit.models import Visit
from visit.views import VisitViewSet


class FakeVisitQuerySet:
    """The part of the QuerySet API that VisitViewSet uses, backed by a list."""

    model = Visit

    def __init__(self, visits):
        self._visits = list(visits)

    def all(self):
        return FakeVisitQuerySet(self._visits)

    def filter(self, **kwargs):
        visits = self._visits
        for field, value in kwargs.items():
            visits = [visit for visit in visits if getattr(visit, field) == value]
        return FakeVisitQuerySet(visits)

    def get(self, **kwargs):
        matches = [
            visit
            for visit in self._visits
            if all(str(getattr(visit, field)) == str(value) for field, value in kwargs.items())
        ]
        if not matches:
            raise Visit.DoesNotExist
        return matches[0]

    def __iter__(self):
        return iter(self._visits)

    def __len__(self):
        return len(self._visits)


class VisitIdSerializer(serializers.Serializer):
    id = serializers.IntegerField()


PATIENT = User(id=1, email="patient@example.com", full_name="Patient", role=UserRoleChoices.PATIENT)
OTHER_PATIENT = User(id=2, email="other.patient@example.com", full_name="Other", role=UserRoleChoices.PATIENT)
CAREGIVER = User(
    id=3, email="caregiver@example.com", full_name="Caregiver", role=UserRoleChoices.CAREGIVER, is_staff=True
)
OTHER_CAREGIVER = User(
    id=4, email="other.caregiver@example.com", full_name="Other", role=UserRoleChoices.CAREGIVER, is_staff=True
)

OWN_VISIT = Visit(id=10, number="0010", patient=PATIENT, caregiver=CAREGIVER)
FOREIGN_VISIT = Visit(id=20, number="0020", patient=OTHER_PATIENT, caregiver=OTHER_CAREGIVER)

CHANGE_REQUESTS = [
    ("put", "/visits/{id}/"),
    ("patch", "/visits/{id}/"),
    ("delete", "/visits/{id}/"),
    ("post", "/visits/{id}/enter-duty-results/"),
]


def client_for(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def visit_ids(response):
    return [item["id"] for item in response.data]


class VisitAccessTestCase(SimpleTestCase):
    def setUp(self):
        patches = [
            mock.patch.object(VisitViewSet, "queryset", FakeVisitQuerySet([OWN_VISIT, FOREIGN_VISIT])),
            # django-filter only accepts real QuerySets; query-string filtering is not under test here.
            mock.patch.object(VisitViewSet, "filter_backends", []),
            mock.patch.object(VisitViewSet, "get_serializer_class", return_value=VisitIdSerializer),
            # ``destroy`` runs in ``transaction.atomic``, which would open a database connection.
            mock.patch.object(transaction.Atomic, "__enter__", return_value=None),
            mock.patch.object(transaction.Atomic, "__exit__", return_value=False),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        save_patch = mock.patch.object(Visit, "save")
        delete_patch = mock.patch.object(Visit, "delete")
        self.save = save_patch.start()
        self.addCleanup(save_patch.stop)
        self.delete = delete_patch.start()
        self.addCleanup(delete_patch.stop)

    def assert_nothing_changed(self):
        self.save.assert_not_called()
        self.delete.assert_not_called()


class PatientVisitAccessTests(VisitAccessTestCase):
    def test_patient_lists_only_own_visits(self):
        response = client_for(PATIENT).get("/visits/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(visit_ids(response), [OWN_VISIT.id])

    def test_patient_retrieves_own_visit(self):
        response = client_for(PATIENT).get(f"/visits/{OWN_VISIT.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], OWN_VISIT.id)

    def test_patient_gets_404_for_foreign_visit(self):
        for url in ["/visits/{id}/", "/visits/{id}/duty-results/"]:
            with self.subTest(url=url):
                response = client_for(PATIENT).get(url.format(id=FOREIGN_VISIT.id))
                self.assertEqual(response.status_code, 404)

    def test_patient_cannot_change_visits(self):
        for visit_name, visit in [("own", OWN_VISIT), ("foreign", FOREIGN_VISIT)]:
            for method, url in CHANGE_REQUESTS:
                with self.subTest(visit=visit_name, method=method, url=url):
                    response = getattr(client_for(PATIENT), method)(url.format(id=visit.id), {}, format="json")
                    self.assertEqual(response.status_code, 403)
                    self.assert_nothing_changed()


class CaregiverVisitAccessTests(VisitAccessTestCase):
    def test_caregiver_lists_only_assigned_visits(self):
        response = client_for(CAREGIVER).get("/visits/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(visit_ids(response), [OWN_VISIT.id])

    def test_caregiver_retrieves_assigned_visit(self):
        response = client_for(CAREGIVER).get(f"/visits/{OWN_VISIT.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], OWN_VISIT.id)

    def test_caregiver_gets_404_reading_foreign_visit(self):
        for url in ["/visits/{id}/", "/visits/{id}/duty-results/"]:
            with self.subTest(url=url):
                response = client_for(CAREGIVER).get(url.format(id=FOREIGN_VISIT.id))
                self.assertEqual(response.status_code, 404)

    def test_caregiver_gets_404_changing_foreign_visit(self):
        for method, url in CHANGE_REQUESTS:
            with self.subTest(method=method, url=url):
                response = getattr(client_for(CAREGIVER), method)(url.format(id=FOREIGN_VISIT.id), {}, format="json")
                self.assertEqual(response.status_code, 404)
                self.assert_nothing_changed()

    def test_caregiver_does_not_see_visits_of_own_patient_assigned_elsewhere(self):
        visit = Visit(id=30, number="0030", patient=PATIENT, caregiver=OTHER_CAREGIVER)
        with mock.patch.object(VisitViewSet, "queryset", FakeVisitQuerySet([OWN_VISIT, visit])):
            client = client_for(CAREGIVER)
            self.assertEqual(visit_ids(client.get("/visits/")), [OWN_VISIT.id])
            self.assertEqual(client.get(f"/visits/{visit.id}/").status_code, 404)
