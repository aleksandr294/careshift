# Design

## Context

DRF calls `validate_<field_name>` for each field. `CreateUpdateVisitSerializer` defines `validate_start_datetime` for the field `start_date_time`, so the check is dead code. The existing tests run without a database or broker (`careshift_app/tests/conftest.py` only calls `django.setup()`), and `PrimaryKeyRelatedField` for `patient`/`duties` queries the database during `is_valid()`.

With `USE_TZ=True`, DRF's `DateTimeField` converts an aware input to the current time zone (UTC), so offsets are already normalised. django-filter's `DateRangeField` turns `date_after`/`date_before` into `00:00:00` and `23:59:59.999999` of that date, made aware in the current time zone.

## Goals / Non-Goals

**Goals:**
- The past check runs through the normal DRF validation path.
- Tests pin the offset and day-boundary behaviour described in the specs.

**Non-Goals:**
- No change to the filter logic, the time zone setting, the error message text or the constant `ERROR_START_DATETIME`.
- No database-backed tests.

## Decisions

- **Rename only.** `validate_start_datetime` → `validate_start_date_time`; the body stays the same. Offsets need no extra code because DRF normalises aware datetimes before the validator runs, and comparing aware datetimes compares instants.
- **Tests through `is_valid()` without a DB.** Patch `PrimaryKeyRelatedField.to_internal_value` to return in-memory objects (a patient `User`, duties with a `duration`), so the full field + `validate_*` + `validate` chain runs. Alternative: a real test database — rejected, the suite is DB-free by design. The 400 is checked through `VisitViewSet.as_view({"post": "create"})` with `APIRequestFactory`; a past start fails validation before any save.
- **Filter tests on the built query.** Run `VisitFilterSet(data, queryset=Visit.objects.all()).qs` and read the lookups and bounds from `query.where`, like `tests/test_visit_views.py` already does. No SQL is executed.
- **Django test classes.** Per the card comment, new tests use `django.test.SimpleTestCase` (`assert*`, `subTest`) and no pytest imports. `SimpleTestCase` also fails loudly if a test touches the DB. They run under the repository's existing `pytest` runner unchanged.
- **Freeze "now" by choosing relative times** (`timezone.now() ± 1h`) instead of adding a time-freezing dependency.

## Risks / Trade-offs

- [Clients that create visits in the past start getting 400] → This is the intended fix; documented in the proposal.
- [Patching `to_internal_value` hides relation errors] → Only used in the new tests; patient role and duty-count checks still run because they are `validate_*` methods.
