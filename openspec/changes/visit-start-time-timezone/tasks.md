# Tasks

## 1. Start time check

- [x] 1.1 Add `careshift_app/tests/test_visit_start_time.py` (`SimpleTestCase`, no DB): past start rejected via `is_valid()` on create and partial update, future start accepted, POST `/visits/` with a past start answers 400 with a `start_date_time` error; verify the past-start tests fail on the current code with `.venv/bin/pytest`
- [x] 1.2 Rename `CreateUpdateVisitSerializer.validate_start_datetime` to `validate_start_date_time`; verify the tests from 1.1 pass

## 2. Time-zone offsets

- [x] 2.1 Add tests via `is_valid()` that the same instant written with `Z`, `+03:00` and `-05:00` gives the same start and end time, a past instant with a positive offset is rejected and a future instant with a negative offset is accepted; verify they pass with `.venv/bin/pytest`

## 3. Date filter day boundaries

- [x] 3.1 Add `careshift_app/tests/test_visit_filters.py` (`SimpleTestCase`, no DB) checking the bounds `VisitFilterSet` builds for `date_after`/`date_before` (one-day range, start only, end only): `00:00:00` and `23:59:59.999999` UTC, overlap lookups on `end_date_time`/`start_date_time`; verify they pass with `.venv/bin/pytest`

## 4. Verify

- [x] 4.1 Run `.venv/bin/pytest`, `.venv/bin/ruff check .`, `.venv/bin/black --check .` and `.venv/bin/isort --check-only` on the changed files in `careshift_app`; all pass
