## Why
Updating a visit is broken (found by reading the code, not yet reproduced): `CreateUpdateVisitSerializer.update` calls `instance.duties.all().delete()`, which deletes the `Duty` rows from the shared catalogue (and, through the cascade, the `DutyResult` rows of other visits) instead of only unlinking them. `update` also returns `None`, so DRF fails the PUT, and `validate` reads `attrs["start_date_time"]` and `attrs["duties"]`, so a partial PATCH cannot work. PATCH is also not routed to the write serializer.

## What Changes
- Tests first: DB-free tests that reproduce each bug (catalogue delete, missing return value, partial PATCH).
- Visit update replaces only the visit-duty link (`duties.set`), never deletes `Duty` objects.
- `update` returns the instance; PUT answers 200.
- PATCH (`partial_update`) uses the create/update serializer; `validate` falls back to the visit's current `start_date_time` and duties for fields not sent, so the end time stays correct.

## Capabilities
### New Capabilities
- `visit-management`: how caregivers update visits and how a visit update affects its duties and the duty catalogue.

## Impact
`careshift_app/visit/serializers.py`, `careshift_app/visit/views.py`, `careshift_app/tests/`. No migrations, no API shape change.
