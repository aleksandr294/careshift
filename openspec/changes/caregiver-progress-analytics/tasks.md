# Tasks

## 1. Model mapping

- [x] 1.1 Add `archived_stamp` to the analytics `Visit` and `DutyResult` models, add a `VisitDuty` model for `visits_duties` and point foreign keys at `users`, `visits` and `duties`; verify `python -c "import components.visit.models, components.duty.models"` succeeds

## 2. Progress query

- [x] 2.1 Add `build_caregiver_progress_query(caregiver_id)` and make `VisitRepository.get_analytics_by_caregiver(conn, caregiver)` execute it; update the endpoint call; verify with `ruff check .` and `black --check .`
- [x] 2.2 Add `tests/test_caregiver_progress.py` that runs the query on SQLite data with every status, archived visits and results, a visit without results, a partially done visit, a duty with several results and two caregivers, plus a caregiver without visits; verify `pytest` passes
- [x] 2.3 Describe `visit_count` and `duty_count` in `careshift_analytics/Readme.md`; verify the README states both definitions

## Workflow follow-up

- Archive the change after review.
