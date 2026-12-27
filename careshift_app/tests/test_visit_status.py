from types import SimpleNamespace

import pytest

from visit.enums import VisitStatusChoices as S
from visit.status import (
    RESULTS_OPEN_STATUSES,
    InvalidStatusTransition,
    can_transition,
    change_status,
    status_after_results,
)

ALLOWED = {
    (S.SCHEDULED, S.IN_PROGRESS),
    (S.SCHEDULED, S.COMPLETED),
    (S.SCHEDULED, S.CANCELED),
    (S.SCHEDULED, S.MISSED),
    (S.IN_PROGRESS, S.COMPLETED),
    (S.IN_PROGRESS, S.CANCELED),
}
ALL_PAIRS = [(current, new) for current in S.values for new in S.values if current != new]


@pytest.mark.parametrize("current,new", sorted(ALLOWED))
def test_allowed_transitions(current, new):
    visit = SimpleNamespace(status=current)
    assert can_transition(current, new)
    change_status(visit, new)
    assert visit.status == new


@pytest.mark.parametrize("current,new", [pair for pair in ALL_PAIRS if pair not in ALLOWED])
def test_refused_transitions(current, new):
    visit = SimpleNamespace(status=current)
    assert not can_transition(current, new)
    with pytest.raises(InvalidStatusTransition):
        change_status(visit, new)
    assert visit.status == current


@pytest.mark.parametrize("final", [S.COMPLETED, S.CANCELED, S.MISSED])
def test_final_statuses_have_no_way_out(final):
    assert not any(can_transition(final, new) for new in S.values)


@pytest.mark.parametrize("status", S.values)
def test_same_status_is_noop(status):
    visit = SimpleNamespace(status=status)
    change_status(visit, status)
    assert visit.status == status


def test_results_open_only_for_scheduled_and_in_progress():
    assert RESULTS_OPEN_STATUSES == {S.SCHEDULED, S.IN_PROGRESS}


@pytest.mark.parametrize(
    "duty_ids,done_ids,expected",
    [
        ({1, 2}, {1, 2}, S.COMPLETED),
        ({1, 2}, {1}, S.IN_PROGRESS),
        ({1, 2}, set(), S.IN_PROGRESS),
        ({1}, {1, 3}, S.COMPLETED),
        (set(), set(), S.IN_PROGRESS),
    ],
    ids=["all_done", "partial", "none_done", "extra_done_ignored", "no_duties"],
)
def test_status_after_results(duty_ids, done_ids, expected):
    assert status_after_results(duty_ids, done_ids) == expected
