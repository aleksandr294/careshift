## 1. Status transitions

- [x] 1.1 Add `visit/constants.py`, `visit/exceptions.py` and `visit/utils.py` with the transition table, `can_transition`, `change_status`, `InvalidStatusTransition`, `RESULTS_OPEN_STATUSES` and `status_after_results`; cover every allowed and refused transition and the completion rule in `tests/test_visit_status.py` and verify with `.venv/bin/pytest`

## 2. Duty results

- [x] 2.1 `EnterDutyResultSerializer.status` becomes a `ChoiceField` over `DutyResultStatusChoices`; tests reject unknown and empty values and accept `done` / `not_done`
- [x] 2.2 `EnterDutyResultListSerializer.create` updates an existing active result per duty and creates one only when none exists; tests cover first and repeated submission
- [x] 2.3 `EnterDutyResultListSerializer.save` locks the visit, rejects closed visits with 400 and sets `completed` / `in_progress` via `status_after_results` and `change_status`; tests cover partial, not done, all done, later completion, missed and completed visits, plus the existing duty-not-in-visit and duplicate checks

## 3. Cancel and missed job

- [x] 3.1 Add the caregiver-only `cancel` action to `VisitViewSet` (200 with `id`/`status`, 400 for a final status); tests cover cancel of scheduled/in-progress, refused cancel, and 403 for patient/admin
- [x] 3.2 `check_visits` filters on `status=scheduled` and `end_date_time__lt=now`; a test asserts the filter and the `missed` update

## 4. Docs and verification

- [x] 4.1 Describe the transitions, the cancel endpoint and the result rules in `careshift_app/Readme.md` and update "How it works" in the root `Readme.md`
- [x] 4.2 Run `.venv/bin/pytest`, `.venv/bin/ruff check .`, `.venv/bin/black --check .` and `.venv/bin/isort --check-only` on changed files in `careshift_app`; all pass
