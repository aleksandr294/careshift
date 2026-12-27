from types import SimpleNamespace

from django.test import SimpleTestCase

from visit.constants import RESULTS_OPEN_STATUSES
from visit.enums import VisitStatusChoices as S
from visit.exceptions import InvalidStatusTransition
from visit.utils import can_transition, change_status, status_after_results

ALLOWED = {
    (S.SCHEDULED, S.IN_PROGRESS),
    (S.SCHEDULED, S.COMPLETED),
    (S.SCHEDULED, S.CANCELED),
    (S.SCHEDULED, S.MISSED),
    (S.IN_PROGRESS, S.COMPLETED),
    (S.IN_PROGRESS, S.CANCELED),
}
ALL_PAIRS = [(current, new) for current in S.values for new in S.values if current != new]


class VisitStatusTransitionTests(SimpleTestCase):
    def test_allowed_transitions(self):
        for current, new in sorted(ALLOWED):
            with self.subTest(current=current, new=new):
                visit = SimpleNamespace(status=current)
                self.assertTrue(can_transition(current, new))
                change_status(visit, new)
                self.assertEqual(visit.status, new)

    def test_refused_transitions(self):
        for current, new in [pair for pair in ALL_PAIRS if pair not in ALLOWED]:
            with self.subTest(current=current, new=new):
                visit = SimpleNamespace(status=current)
                self.assertFalse(can_transition(current, new))
                with self.assertRaises(InvalidStatusTransition):
                    change_status(visit, new)
                self.assertEqual(visit.status, current)

    def test_final_statuses_have_no_way_out(self):
        for final in (S.COMPLETED, S.CANCELED, S.MISSED):
            with self.subTest(final=final):
                self.assertFalse(any(can_transition(final, new) for new in S.values))

    def test_same_status_is_noop(self):
        for status in S.values:
            with self.subTest(status=status):
                visit = SimpleNamespace(status=status)
                change_status(visit, status)
                self.assertEqual(visit.status, status)

    def test_results_open_only_for_scheduled_and_in_progress(self):
        self.assertEqual(RESULTS_OPEN_STATUSES, {S.SCHEDULED, S.IN_PROGRESS})


class StatusAfterResultsTests(SimpleTestCase):
    def test_status_after_results(self):
        cases = [
            ("all_done", {1, 2}, {1, 2}, S.COMPLETED),
            ("partial", {1, 2}, {1}, S.IN_PROGRESS),
            ("none_done", {1, 2}, set(), S.IN_PROGRESS),
            ("extra_done_ignored", {1}, {1, 3}, S.COMPLETED),
            ("no_duties", set(), set(), S.IN_PROGRESS),
        ]
        for case, duty_ids, done_ids, expected in cases:
            with self.subTest(case):
                self.assertEqual(status_after_results(duty_ids, done_ids), expected)
