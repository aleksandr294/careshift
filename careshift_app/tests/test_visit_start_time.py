from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.relations import PrimaryKeyRelatedField
from rest_framework.test import APIRequestFactory, force_authenticate

from user.enums import UserRoleChoices
from user.models import User
from visit import constants
from visit.serializers import CreateUpdateVisitSerializer
from visit.views import VisitViewSet

CAREGIVER = User(id=1, email="caregiver@example.com", role=UserRoleChoices.CAREGIVER)
PATIENT = User(id=2, email="patient@example.com", role=UserRoleChoices.PATIENT)
DUTIES = {
    10: SimpleNamespace(pk=10, duration=timedelta(minutes=10)),
    20: SimpleNamespace(pk=20, duration=timedelta(minutes=20)),
}
RELATED = {PATIENT.pk: PATIENT, **DUTIES}

PLUS_3 = dt_timezone(timedelta(hours=3))
MINUS_5 = dt_timezone(timedelta(hours=-5))


def resolve_related(field, data):
    """Stands in for the DB lookup of ``patient`` and ``duties`` primary keys."""
    return RELATED[int(data)]


class NoDbRelationsMixin:
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(
            PrimaryKeyRelatedField, "to_internal_value", autospec=True, side_effect=resolve_related
        )
        patcher.start()
        self.addCleanup(patcher.stop)


def visit_data(start):
    return {
        "patient": PATIENT.pk,
        "duties": list(DUTIES),
        "start_date_time": start.isoformat() if isinstance(start, datetime) else start,
        "description": "Morning visit",
    }


def make_serializer(data, instance=None, partial=False):
    return CreateUpdateVisitSerializer(
        instance, data=data, partial=partial, context={"extra_data": {"user": CAREGIVER}}
    )


def make_visit(start):
    duties_manager = mock.MagicMock()
    duties_manager.all.return_value = list(DUTIES.values())
    return SimpleNamespace(start_date_time=start, duties=duties_manager)


class VisitStartInPastTests(NoDbRelationsMixin, SimpleTestCase):
    def test_create_rejects_past_start(self):
        serializer = make_serializer(visit_data(timezone.now() - timedelta(hours=1)))

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors["start_date_time"], [constants.ERROR_START_DATETIME])

    def test_partial_update_rejects_past_start(self):
        visit = make_visit(timezone.now() + timedelta(days=1))
        past = timezone.now() - timedelta(minutes=1)
        serializer = make_serializer({"start_date_time": past.isoformat()}, instance=visit, partial=True)

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors["start_date_time"], [constants.ERROR_START_DATETIME])

    def test_create_accepts_future_start(self):
        start = timezone.now() + timedelta(hours=1)
        serializer = make_serializer(visit_data(start))

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["start_date_time"], start)
        self.assertEqual(serializer.validated_data["end_date_time"], start + timedelta(minutes=30))

    def test_api_create_with_past_start_answers_400(self):
        request = APIRequestFactory().post("/visits/", visit_data(timezone.now() - timedelta(hours=1)), format="json")
        force_authenticate(request, user=CAREGIVER)

        with mock.patch.object(CreateUpdateVisitSerializer, "create") as create:
            response = VisitViewSet.as_view({"post": "create"})(request)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["start_date_time"], [constants.ERROR_START_DATETIME])
        create.assert_not_called()


class VisitStartOffsetTests(NoDbRelationsMixin, SimpleTestCase):
    def test_same_instant_with_different_offsets_is_handled_identically(self):
        expected_start = datetime(2030, 1, 1, 9, 0, tzinfo=dt_timezone.utc)

        for value in ("2030-01-01T09:00:00Z", "2030-01-01T12:00:00+03:00", "2030-01-01T04:00:00-05:00"):
            with self.subTest(start_date_time=value):
                serializer = make_serializer(visit_data(value))

                self.assertTrue(serializer.is_valid(), serializer.errors)
                start = serializer.validated_data["start_date_time"]
                self.assertEqual(start, expected_start)
                self.assertEqual(start.utcoffset(), timedelta(0))
                self.assertEqual(serializer.validated_data["end_date_time"], expected_start + timedelta(minutes=30))

    def test_past_instant_with_positive_offset_is_rejected(self):
        # The wall-clock time in +03:00 is later than the UTC wall-clock time now, the instant is not.
        past = (timezone.now() - timedelta(hours=1)).astimezone(PLUS_3)
        self.assertGreater(past.replace(tzinfo=None), timezone.now().replace(tzinfo=None))

        serializer = make_serializer(visit_data(past))

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors["start_date_time"], [constants.ERROR_START_DATETIME])

    def test_future_instant_with_negative_offset_is_accepted(self):
        # The wall-clock time in -05:00 is earlier than the UTC wall-clock time now, the instant is not.
        future = (timezone.now() + timedelta(hours=1)).astimezone(MINUS_5)
        self.assertLess(future.replace(tzinfo=None), timezone.now().replace(tzinfo=None))

        serializer = make_serializer(visit_data(future))

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["start_date_time"], future)
