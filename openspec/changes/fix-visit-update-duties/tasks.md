## 1. Reproduce the bugs with tests

- [x] 1.1 Add DB-free tests in `careshift_app/tests/test_visit_update.py`: update never deletes duties and calls `duties.set`, update returns the instance, partial `validate` falls back to instance start time/duties, PATCH uses the write serializer; verify they fail on the current code with `.venv/bin/pytest`

## 2. Fix

- [x] 2.1 `CreateUpdateVisitSerializer.validate`: use instance values for missing `start_date_time`/`duties` when computing `end_date_time`; verify with the partial-validate tests
- [x] 2.2 `CreateUpdateVisitSerializer.update`: replace only the link with `duties.set`, drop the delete, return the instance; verify with the update tests
- [x] 2.3 Route `partial_update` to `CreateUpdateVisitSerializer` in `VisitViewSet`; verify with the PATCH routing test

## 3. Verify

- [x] 3.1 Run `.venv/bin/pytest`, `.venv/bin/ruff check .`, `.venv/bin/black --check .` in `careshift_app` and `.venv/bin/isort --check-only` on the changed files; all pass
