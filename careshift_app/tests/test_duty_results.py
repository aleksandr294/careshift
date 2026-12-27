"""DB-free tests for recording duty results: allowed values, repeated submission and the visit status."""

from contextlib import nullcontext
from itertools import count
from types import SimpleNamespace
from unittest import mock

import pytest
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


@pytest.fixture
def store():
    return FakeResultStore()


@pytest.fixture
def no_db(store):
    """Duties resolve by primary key, results live in ``store``, the visit lock returns the visit in context."""

    locked = SimpleNamespace(visit=None)

    with (
        mock.patch.object(PrimaryKeyRelatedField, "get_queryset", fake_duty_queryset),
        mock.patch.object(visit_serializers.transaction, "atomic", return_value=nullcontext()),
        mock.patch.object(visit_serializers.DutyResult, "objects", store),
        mock.patch.object(visit_serializers.Visit, "objects") as visit_objects,
    ):
        visit_objects.select_for_update.return_value.get.side_effect = lambda pk: locked.visit
        yield locked


def submit(visit, results):
    serializer = EnterDutyResultSerializer(data=results, many=True, context={"extra_data": {"visit": visit}})
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return serializer


def submit_for(no_db, visit, results):
    no_db.visit = visit
    return submit(visit, results)


# --- result status values -------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["finished", "", "DONE", "not done", None, 1])
def test_unknown_status_is_rejected_and_nothing_stored(no_db, store, value):
    visit = make_visit(store)
    with pytest.raises(ValidationError) as exc:
        submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": value}])
    assert "status" in str(exc.value.detail)
    assert store.rows == []
    assert visit.status == S.SCHEDULED


def test_known_status_values_are_accepted(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "not_done"}])
    assert {(row.duty_id, row.status) for row in store.rows} == {(DUTY_A, R.DONE), (DUTY_B, R.NOT_DONE)}


def test_status_field_is_a_choice_of_the_enum():
    field = EnterDutyResultSerializer().fields["status"]
    assert set(field.choices) == set(R.values)


# --- invalid duties ---------------------------------------------------------------------------------------------


def test_duty_not_in_visit_is_rejected(no_db, store):
    with pytest.raises(ValidationError) as exc:
        submit_for(no_db, make_visit(store), [{"duty_id": OTHER_DUTY, "status": "done"}])
    assert str(OTHER_DUTY) in str(exc.value.detail)
    assert store.rows == []


def test_duplicate_duty_in_request_is_rejected(no_db, store):
    with pytest.raises(ValidationError) as exc:
        submit_for(
            no_db, make_visit(store), [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_A, "status": "not_done"}]
        )
    assert constants.DUPLICATE_DUTIES in str(exc.value.detail)
    assert store.rows == []


# --- repeated submission ----------------------------------------------------------------------------------------


def test_repeated_submission_updates_the_result(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "not_done"}])
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}])

    assert len(store.rows) == 1
    assert store.rows[0].status == R.DONE


def test_repeated_submission_returns_the_updated_result(no_db, store):
    visit = make_visit(store)
    first = submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "not_done"}]).instance
    second = submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}]).instance
    assert second[0] is first[0]


def test_results_of_other_duties_are_kept(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}])
    submit_for(no_db, visit, [{"duty_id": DUTY_B, "status": "not_done"}])

    assert {(row.duty_id, row.status) for row in store.rows} == {(DUTY_A, R.DONE), (DUTY_B, R.NOT_DONE)}


def test_archived_results_are_not_updated(no_db, store):
    visit = make_visit(store)
    archived = store.create(visit=visit, duty=SimpleNamespace(id=DUTY_A), status=R.NOT_DONE)
    archived.archived_stamp = "2026-01-01"

    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}])

    assert archived.status == R.NOT_DONE
    assert len(store.rows) == 2


def test_legacy_duplicates_are_all_updated(no_db, store):
    visit = make_visit(store, duty_ids=(DUTY_A,))
    for _ in range(2):
        store.create(visit=visit, duty=SimpleNamespace(id=DUTY_A), status=R.NOT_DONE)

    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}])

    assert [row.status for row in store.rows] == [R.DONE, R.DONE]
    assert visit.status == S.COMPLETED


# --- visit status after results ---------------------------------------------------------------------------------


def test_partial_results_keep_visit_in_progress(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}])
    assert visit.status == S.IN_PROGRESS
    visit.save.assert_called_with(update_fields=["status", "updated_at"])


def test_not_done_duty_keeps_visit_in_progress(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "not_done"}])
    assert visit.status == S.IN_PROGRESS


def test_all_duties_done_completes_visit(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "done"}])
    assert visit.status == S.COMPLETED


def test_later_submission_completes_visit(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}, {"duty_id": DUTY_B, "status": "not_done"}])
    assert visit.status == S.IN_PROGRESS

    submit_for(no_db, visit, [{"duty_id": DUTY_B, "status": "done"}])
    assert visit.status == S.COMPLETED


def test_done_changed_to_not_done_keeps_in_progress(no_db, store):
    visit = make_visit(store)
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}])
    submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "not_done"}, {"duty_id": DUTY_B, "status": "done"}])
    assert visit.status == S.IN_PROGRESS


@pytest.mark.parametrize("status", [S.COMPLETED, S.CANCELED, S.MISSED])
def test_results_rejected_for_closed_visit(no_db, store, status):
    visit = make_visit(store, status=status)
    with pytest.raises(ValidationError) as exc:
        submit_for(no_db, visit, [{"duty_id": DUTY_A, "status": "done"}])
    assert constants.RESULTS_CLOSED.format(status) in str(exc.value.detail)
    assert store.rows == []
    assert visit.status == status
    visit.save.assert_not_called()


def test_save_uses_the_locked_visit_row(no_db, store):
    """A visit that turned ``missed`` after ``get_object`` is rejected, because the status is read under lock."""
    stale = make_visit(store, status=S.SCHEDULED)
    no_db.visit = make_visit(store, status=S.MISSED)

    with pytest.raises(ValidationError):
        submit(stale, [{"duty_id": DUTY_A, "status": "done"}])
    assert store.rows == []
    visit_serializers.Visit.objects.select_for_update.return_value.get.assert_called_with(pk=stale.pk)
