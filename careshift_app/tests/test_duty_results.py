"""DB-free tests for recording duty results: allowed values, repeated submission and the visit status."""

from contextlib import nullcontext
from itertools import count
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError
from rest_framework.relations import PrimaryKeyRelatedField

from duty.enums import DutyResultStatusChoices as R
from visit import constants
from visit import serializers as visit_serializers
from visit.enums import VisitStatusChoices as S
from visit.serializers import EnterDutyResultSerializer

DUTY_A, DUTY_B, OTHER_DUTY = 1, 2, 99


class FakeQuerySet:
    def __init__(self, rows):
        self.rows = rows

    def update(self, **values):
        for row in self.rows:
            for key, value in values.items():
                setattr(row, key, value)
        return len(self.rows)

    def order_by(self, *fields):
        return FakeQuerySet(sorted(self.rows, key=lambda row: row.id))

    def first(self):
        return self.rows[0] if self.rows else None

    def values_list(self, field, flat=False):
        return [getattr(row, field) for row in self.rows]


class FakeResultStore:
    """In-memory stand-in for ``DutyResult.objects`` and ``visit.duty_results``."""

    def __init__(self):
        self.rows = []
        self.ids = count(1)

    def matching(self, **lookups):
        def matches(row):
            for key, value in lookups.items():
                if key == "archived_stamp__isnull":
                    if (row.archived_stamp is None) != value:
                        return False
                elif getattr(row, key) != value:
                    return False
            return True

        return [row for row in self.rows if matches(row)]

    def filter(self, **lookups):
        return FakeQuerySet(self.matching(**lookups))

    def create(self, **values):
        row = SimpleNamespace(id=next(self.ids), archived_stamp=None, **values)
        row.duty_id = row.duty.id
        self.rows.append(row)
        return row


class FakeVisitResults:
    def __init__(self, store, visit):
        self.store = store
        self.visit = visit

    def filter(self, **lookups):
        return self.store.filter(visit=self.visit, **lookups)


def make_visit(store, duty_ids=(DUTY_A, DUTY_B), status=S.SCHEDULED):
    visit = SimpleNamespace(pk=7, status=status, save=mock.MagicMock())
    visit.duties = mock.MagicMock()
    visit.duties.values_list.return_value = list(duty_ids)
    visit.duty_results = FakeVisitResults(store, visit)
    return visit


def fake_duty_queryset(self):
    return SimpleNamespace(get=lambda pk: SimpleNamespace(id=int(pk)))


class DutyResultTestCase(SimpleTestCase):
    """Duties resolve by primary key, results live in ``self.store``, the visit lock returns ``self.locked_visit``."""

    def setUp(self):
        self.store = FakeResultStore()
        self.locked_visit = None
        patchers = [
            mock.patch.object(PrimaryKeyRelatedField, "get_queryset", fake_duty_queryset),
            mock.patch.object(visit_serializers.transaction, "atomic", return_value=nullcontext()),
            mock.patch.object(visit_serializers.DutyResult, "objects", self.store),
        ]
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        visit_patcher = mock.patch.object(visit_serializers.Visit, "objects")
        self.visit_objects = visit_patcher.start()
        self.addCleanup(visit_patcher.stop)
        self.visit_objects.select_for_update.return_value.get.side_effect = lambda pk: self.locked_visit

    def make_visit(self, duty_ids=(DUTY_A, DUTY_B), status=S.SCHEDULED):
        return make_visit(self.store, duty_ids=duty_ids, status=status)

    def submit(self, visit, results):
        serializer = EnterDutyResultSerializer(data=results, many=True, context={"extra_data": {"visit": visit}})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return serializer

    def submit_for(self, visit, results):
        self.locked_visit = visit
        return self.submit(visit, results)


class ResultStatusValueTests(DutyResultTestCase):
    def test_unknown_status_is_rejected_and_nothing_stored(self):
        for value in ("finished", "", "DONE", "not done", None, 1):
            with self.subTest(value=value):
                visit = self.make_visit()
                with self.assertRaises(ValidationError) as exc:
                    self.submit_for(visit, [{"duty_id": DUTY_A, "status": value}])
                self.assertIn("status", str(exc.exception.detail))
                self.assertEqual(self.store.rows, [])
                self.assertEqual(visit.status, S.SCHEDULED)

    def test_known_status_values_are_accepted(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "not_done"}])
        self.assertEqual(
            {(row.duty_id, row.status) for row in self.store.rows}, {(DUTY_A, R.DONE), (DUTY_B, R.NOT_DONE)}
        )

    def test_status_field_is_a_choice_of_the_enum(self):
        field = EnterDutyResultSerializer().fields["status"]
        self.assertEqual(set(field.choices), set(R.values))


class InvalidDutyTests(DutyResultTestCase):
    def test_duty_not_in_visit_is_rejected(self):
        with self.assertRaises(ValidationError) as exc:
            self.submit_for(self.make_visit(), [{"duty_id": OTHER_DUTY, "status": "done"}])
        self.assertIn(str(OTHER_DUTY), str(exc.exception.detail))
        self.assertEqual(self.store.rows, [])

    def test_duplicate_duty_in_request_is_rejected(self):
        with self.assertRaises(ValidationError) as exc:
            self.submit_for(
                self.make_visit(),
                [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_A, "status": "not_done"}],
            )
        self.assertIn(constants.DUPLICATE_DUTIES, str(exc.exception.detail))
        self.assertEqual(self.store.rows, [])


class RepeatedSubmissionTests(DutyResultTestCase):
    def test_repeated_submission_updates_the_result(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "not_done"}])
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}])

        self.assertEqual(len(self.store.rows), 1)
        self.assertEqual(self.store.rows[0].status, R.DONE)

    def test_repeated_submission_returns_the_updated_result(self):
        visit = self.make_visit()
        first = self.submit_for(visit, [{"duty_id": DUTY_A, "status": "not_done"}]).instance
        second = self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}]).instance
        self.assertIs(second[0], first[0])

    def test_results_of_other_duties_are_kept(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}])
        self.submit_for(visit, [{"duty_id": DUTY_B, "status": "not_done"}])

        self.assertEqual(
            {(row.duty_id, row.status) for row in self.store.rows}, {(DUTY_A, R.DONE), (DUTY_B, R.NOT_DONE)}
        )

    def test_archived_results_are_not_updated(self):
        visit = self.make_visit()
        archived = self.store.create(visit=visit, duty=SimpleNamespace(id=DUTY_A), status=R.NOT_DONE)
        archived.archived_stamp = "2026-01-01"

        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}])

        self.assertEqual(archived.status, R.NOT_DONE)
        self.assertEqual(len(self.store.rows), 2)

    def test_legacy_duplicates_are_all_updated(self):
        visit = self.make_visit(duty_ids=(DUTY_A,))
        for _ in range(2):
            self.store.create(visit=visit, duty=SimpleNamespace(id=DUTY_A), status=R.NOT_DONE)

        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}])

        self.assertEqual([row.status for row in self.store.rows], [R.DONE, R.DONE])
        self.assertEqual(visit.status, S.COMPLETED)


class VisitStatusAfterResultsTests(DutyResultTestCase):
    def test_partial_results_keep_visit_in_progress(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}])
        self.assertEqual(visit.status, S.IN_PROGRESS)
        visit.save.assert_called_with(update_fields=["status", "updated_at"])

    def test_not_done_duty_keeps_visit_in_progress(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "not_done"}])
        self.assertEqual(visit.status, S.IN_PROGRESS)

    def test_all_duties_done_completes_visit(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "done"}])
        self.assertEqual(visit.status, S.COMPLETED)

    def test_later_submission_completes_visit(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "not_done"}])
        self.assertEqual(visit.status, S.IN_PROGRESS)

        self.submit_for(visit, [{"duty_id": DUTY_B, "status": "done"}])
        self.assertEqual(visit.status, S.COMPLETED)

    def test_done_changed_to_not_done_keeps_in_progress(self):
        visit = self.make_visit()
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}])
        self.submit_for(visit, [{"duty_id": DUTY_A, "status": "not_done"}, {"duty_id": DUTY_B, "status": "done"}])
        self.assertEqual(visit.status, S.IN_PROGRESS)

    def test_results_rejected_for_closed_visit(self):
        for status in (S.COMPLETED, S.CANCELED, S.MISSED):
            with self.subTest(status=status):
                visit = self.make_visit(status=status)
                with self.assertRaises(ValidationError) as exc:
                    self.submit_for(visit, [{"duty_id": DUTY_A, "status": "done"}])
                self.assertIn(constants.RESULTS_CLOSED.format(status), str(exc.exception.detail))
                self.assertEqual(self.store.rows, [])
                self.assertEqual(visit.status, status)
                visit.save.assert_not_called()

    def test_save_uses_the_locked_visit_row(self):
        """A visit that turned ``missed`` after ``get_object`` is rejected, because the status is read under lock."""
        stale = self.make_visit(status=S.SCHEDULED)
        self.locked_visit = self.make_visit(status=S.MISSED)

        with self.assertRaises(ValidationError):
            self.submit(stale, [{"duty_id": DUTY_A, "status": "done"}])
        self.assertEqual(self.store.rows, [])
        self.visit_objects.select_for_update.return_value.get.assert_called_with(pk=stale.pk)
