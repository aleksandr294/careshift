from datetime import datetime
from datetime import timezone as dt_timezone

from django.test import SimpleTestCase

from visit.filters import VisitFilterSet
from visit.models import Visit

DAY_START = datetime(2030, 1, 1, 0, 0, 0, tzinfo=dt_timezone.utc)
DAY_END = datetime(2030, 1, 1, 23, 59, 59, 999999, tzinfo=dt_timezone.utc)


def date_lookups(params):
    """Builds the filtered queryset without running SQL and returns its (field, lookup, bound) triples."""
    filterset = VisitFilterSet(params, queryset=Visit.objects.all())
    assert filterset.is_valid(), filterset.errors
    return {(child.lhs.target.name, child.lookup_name, child.rhs) for child in filterset.qs.query.where.children}


class VisitDateFilterTests(SimpleTestCase):
    def test_one_day_range_covers_the_whole_utc_day(self):
        lookups = date_lookups({"date_after": "2030-01-01", "date_before": "2030-01-01"})

        self.assertEqual(lookups, {("end_date_time", "gte", DAY_START), ("start_date_time", "lte", DAY_END)})

    def test_start_date_only_begins_at_utc_midnight(self):
        lookups = date_lookups({"date_after": "2030-01-01"})

        self.assertEqual(lookups, {("end_date_time", "gte", DAY_START)})

    def test_end_date_only_ends_at_the_last_utc_microsecond(self):
        lookups = date_lookups({"date_before": "2030-01-01"})

        self.assertEqual(lookups, {("start_date_time", "lte", DAY_END)})

    def test_bounds_are_utc(self):
        for _, _, bound in date_lookups({"date_after": "2030-01-01", "date_before": "2030-01-01"}):
            with self.subTest(bound=bound):
                self.assertEqual(bound.utcoffset().total_seconds(), 0)

    def test_visits_crossing_midnight_overlap_the_day(self):
        lookups = date_lookups({"date_after": "2030-01-01", "date_before": "2030-01-01"})
        bounds = {field: bound for field, _, bound in lookups}

        def matches(start, end):
            return end >= bounds["end_date_time"] and start <= bounds["start_date_time"]

        cases = {
            "ends at first moment": (datetime(2029, 12, 31, 23, 30, tzinfo=dt_timezone.utc), DAY_START, True),
            "crosses into the day": (
                datetime(2029, 12, 31, 23, 30, tzinfo=dt_timezone.utc),
                datetime(2030, 1, 1, 0, 30, tzinfo=dt_timezone.utc),
                True,
            ),
            "crosses out of the day": (
                datetime(2030, 1, 1, 23, 30, tzinfo=dt_timezone.utc),
                datetime(2030, 1, 2, 0, 30, tzinfo=dt_timezone.utc),
                True,
            ),
            "starts at last moment": (DAY_END, datetime(2030, 1, 2, 0, 30, tzinfo=dt_timezone.utc), True),
            "previous day": (
                datetime(2029, 12, 31, 22, 0, tzinfo=dt_timezone.utc),
                datetime(2029, 12, 31, 23, 59, 59, 999999, tzinfo=dt_timezone.utc),
                False,
            ),
            "next day": (
                datetime(2030, 1, 2, 0, 0, tzinfo=dt_timezone.utc),
                datetime(2030, 1, 2, 1, 0, tzinfo=dt_timezone.utc),
                False,
            ),
        }
        for name, (start, end, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(matches(start, end), expected)
