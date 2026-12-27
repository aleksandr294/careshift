# Proposal

## Why

`CreateUpdateVisitSerializer` has a method named `validate_start_datetime`, but the field is `start_date_time`. DRF only calls `validate_<field_name>`, so the check never runs and a visit that starts in the past is accepted. The project runs in UTC (`USE_TZ=True`, `TIME_ZONE="UTC"`), but no test covers start times sent with other UTC offsets or the day boundaries of the `date` filter on the visit list.

## What Changes

- Rename `validate_start_datetime` to `validate_start_date_time` so DRF runs it: create, PUT and PATCH with a start time in the past answer 400 with an error on `start_date_time`.
- Add tests that go through `is_valid()` (and through the view for the 400), not a direct call of the validator.
- Add tests for start times sent with different UTC offsets: the same instant is stored identically and the past check compares instants, not wall clock.
- Add tests for the day boundaries of the `date` filter (`date_after` / `date_before`), which are interpreted as whole UTC days.
- New tests use Django's test classes (`django.test.SimpleTestCase`) instead of pytest-specific features, as asked on the card. They stay DB-free and are still collected by the existing test runner.

## Capabilities

### New Capabilities
- `visit-management`: the same capability introduced by the in-flight change `fix-visit-update-duties` (not yet archived). This change adds requirements for the visit start time check, time-zone offsets and the `date` filter.

### Modified Capabilities
<!-- none: openspec/specs/ has no visit-management spec yet -->

## Impact

`careshift_app/visit/serializers.py` (method rename only), new tests in `careshift_app/tests/`. No migrations, no change to the API shape. Clients that relied on creating visits in the past now get 400.
