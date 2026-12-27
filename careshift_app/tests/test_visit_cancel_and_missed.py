"""DB-free tests for cancelling a visit and for the periodic missed check."""

from contextlib import nullcontext
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from user.enums import UserRoleChoices
from user.models import User
from visit import tasks
from visit import views as visit_views
from visit.enums import VisitStatusChoices as S
from visit.views import VisitViewSet

CAREGIVER = User(id=1, email="caregiver@example.com", role=UserRoleChoices.CAREGIVER)


def make_visit(status):
    return SimpleNamespace(pk=5, id=5, status=status, save=mock.MagicMock())


def post_cancel(visit):
    request = APIRequestFactory().post("/visits/5/cancel/", {}, format="json")
    force_authenticate(request, user=CAREGIVER)
    with (
        mock.patch.object(VisitViewSet, "get_object", return_value=SimpleNamespace(pk=visit.pk)),
        mock.patch.object(visit_views.transaction, "atomic", return_value=nullcontext()),
        mock.patch.object(visit_views.Visit, "objects") as visit_objects,
    ):
        visit_objects.select_for_update.return_value.get.return_value = visit
        response = VisitViewSet.as_view({"post": "cancel"})(request, pk=visit.pk)
        visit_objects.select_for_update.return_value.get.assert_called_once_with(pk=visit.pk)
    return response


class CancelVisitTests(SimpleTestCase):
    # Role checks for ``cancel`` (caregiver only, 403 otherwise) are in test_visit_views.py.

    def test_cancel_open_visit(self):
        for status in (S.SCHEDULED, S.IN_PROGRESS):
            with self.subTest(status=status):
                visit = make_visit(status)

                response = post_cancel(visit)

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data, {"id": visit.id, "status": S.CANCELED})
                self.assertEqual(visit.status, S.CANCELED)
                visit.save.assert_called_once_with(update_fields=["status", "updated_at"])

    def test_cancel_final_visit_is_refused(self):
        for status in (S.COMPLETED, S.CANCELED, S.MISSED):
            with self.subTest(status=status):
                visit = make_visit(status)

                response = post_cancel(visit)

                self.assertEqual(response.status_code, 400)
                self.assertEqual(visit.status, status)
                visit.save.assert_not_called()


def apply_check(visits, now):
    """Run ``check_visits`` against in-memory visits by evaluating the filter it builds."""

    def fake_filter(**lookups):
        def matches(visit):
            return visit.status == lookups["status"] and visit.end_date_time < lookups["end_date_time__lt"]

        selected = [visit for visit in visits if matches(visit)]

        def update(status):
            for visit in selected:
                visit.status = status
            return len(selected)

        return SimpleNamespace(update=update)

    with (
        mock.patch.object(tasks.Visit, "objects") as objects,
        mock.patch.object(tasks.timezone, "now", return_value=now),
    ):
        objects.filter.side_effect = fake_filter
        tasks.check_visits()


class CheckVisitsTaskTests(SimpleTestCase):
    def setUp(self):
        patcher = mock.patch.object(tasks.Visit, "objects")
        self.visit_objects = patcher.start()
        self.addCleanup(patcher.stop)

    def test_check_visits_filters_by_end_time_of_scheduled_visits(self):
        now = timezone.now()
        with mock.patch.object(tasks.timezone, "now", return_value=now):
            tasks.check_visits()

        self.visit_objects.filter.assert_called_once_with(status=S.SCHEDULED, end_date_time__lt=now)
        self.visit_objects.filter.return_value.update.assert_called_once_with(status=S.MISSED)

    def test_check_visits_does_not_use_start_time(self):
        tasks.check_visits()

        _, kwargs = self.visit_objects.filter.call_args
        self.assertFalse(any(key.startswith("start_date_time") for key in kwargs))


class CheckVisitsOutcomeTests(SimpleTestCase):
    def test_check_visits_outcome(self):
        cases = [
            ("started_not_ended", S.SCHEDULED, timedelta(minutes=-10), timedelta(minutes=20), S.SCHEDULED),
            ("ended", S.SCHEDULED, timedelta(hours=-2), timedelta(minutes=-1), S.MISSED),
            ("future", S.SCHEDULED, timedelta(hours=1), timedelta(hours=2), S.SCHEDULED),
            ("in_progress", S.IN_PROGRESS, timedelta(hours=-2), timedelta(hours=-1), S.IN_PROGRESS),
            ("completed", S.COMPLETED, timedelta(hours=-2), timedelta(hours=-1), S.COMPLETED),
            ("canceled", S.CANCELED, timedelta(hours=-2), timedelta(hours=-1), S.CANCELED),
        ]
        for case, status, start_offset, end_offset, expected in cases:
            with self.subTest(case):
                now = timezone.now()
                visit = SimpleNamespace(
                    status=status, start_date_time=now + start_offset, end_date_time=now + end_offset
                )

                apply_check([visit], now)

                self.assertEqual(visit.status, expected)
