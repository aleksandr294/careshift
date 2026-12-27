# Proposal

## Why

`GET /analytics/caregivers/progress` is meant to show the work a caregiver still has to do, but its query counts every
visit except `completed` (so `canceled`, `missed` and archived visits are included) and counts duties by non-`done`
result rows, so duties that have no result yet are never counted. The author has decided what "progress" means; the
query has to follow that definition.

## What Changes

- `visit_count` becomes the number of the current caregiver's visits with status `scheduled` or `in_progress` and an
  empty `archived_stamp`.
- `duty_count` becomes the number of duties linked to those visits (the visit-duty link) that have no non-archived
  `done` result in that visit. A duty without any result counts as remaining. A duty counts at most once per visit,
  however many results it has.
- `completed`, `canceled`, `missed` and archived visits are not counted.
- A caregiver with no matching visits gets `0` for both fields.
- The response format (`{"visit_count": int, "duty_count": int}`) does not change.
- The analytics ORM mapping is aligned with the `careshift_app` models and migrations (visit-duty link table,
  `archived_stamp` columns, foreign-key table names).
- Both fields are described in the analytics README.
- Tests run the query on test data.

Out of scope: database schema and visit status changes (handled by a separate card).

## Capabilities

### New Capabilities
- `caregiver-progress-analytics`: what the caregiver progress analytics endpoint reports and how each figure is counted.

### Modified Capabilities

## Impact

- `careshift_analytics/components/visit/repository.py`, `components/visit/models.py`, `components/duty/models.py`,
  `api/endpoints/caregivers.py`, `Readme.md`, new tests under `careshift_analytics/tests/`.
- No API format change, no migration, no new dependency.
