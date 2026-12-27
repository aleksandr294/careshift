## Context
`Visit.status` and `DutyResult.status` are `CharField`s with `choices`, but choices are not enforced by the database and `EnterDutyResultSerializer.status` is a plain `serializers.CharField`. `EnterDutyResultListSerializer.create` uses `bulk_create`, and `save` sets `completed` when no `not_done` result exists. `visit.tasks.check_visits` filters on `start_date_time__lt=now`. The test suite is DB-free (PostgreSQL-only GIN index, no DB in CI), so tests use `unittest.mock`.

## Goals / Non-Goals
**Goals:** the behavior in `specs/duty-results` and `specs/visit-status`; one place that defines allowed transitions; DB-free tests.

**Non-Goals:** database constraints (a unique `(visit, duty)` constraint or a status check constraint would need a data migration for rows that are already duplicated or invalid); exposing `status` in the visit list serializer; re-evaluating the status when a visit's duties are edited; permissions of the existing actions.

## Decisions
- **Transition table** in `visit/constants.py` (with `InvalidStatusTransition` in `visit/exceptions.py` and the helpers in `visit/utils.py`): `ALLOWED_TRANSITIONS: dict[status, frozenset[status]]`, `can_transition(current, new)`, `change_status(visit, new)` that sets the field or raises `InvalidStatusTransition`. Setting the current status again is a no-op (an `in_progress` visit stays `in_progress` after another partial submission). `RESULTS_OPEN_STATUSES = {scheduled, in_progress}`. Alternative: a state-machine library (`django-fsm`) - a new dependency for five states.
- **Result status validation**: `serializers.ChoiceField(choices=DutyResultStatusChoices.choices)` in `EnterDutyResultSerializer`; DRF returns 400 for unknown values before anything is saved.
- **Upsert**: in `create`, per item, `filter(visit, duty, archived_stamp__isnull=True).update(status=...)`; when no row was updated, create one. Updating all matching rows also repairs visits that already hold duplicates from the old behavior without a migration. Alternative: `update_or_create` - raises `MultipleObjectsReturned` on those legacy duplicates.
- **Completion rule**: a pure function `status_after_results(duty_ids, done_duty_ids)` returns `completed` when the visit has duties and all are done, else `in_progress`. `save` computes `done_duty_ids` from active `done` results after the upsert and calls `change_status`.
- **Locking and open-visit check**: `save` runs in `transaction.atomic()`, re-reads the visit with `select_for_update()`, and raises a 400 `ValidationError` if its status is not in `RESULTS_OPEN_STATUSES`. This prevents a race with the Celery job flipping the visit to `missed` between the check and the write.
- **Cancel**: `@action(detail=True, methods=["post"], url_path="cancel")` restricted to `IsCaregiver` in `PERMISSIONS`; uses `get_object()` (own visits only), `change_status(visit, canceled)`, `save(update_fields=["status", "updated_at"])`, responds `{"id", "status"}` through a small `VisitStatusSerializer`; `InvalidStatusTransition` maps to 400.
- **Missed job**: filter `status=scheduled, end_date_time__lt=now`. A single `UPDATE ... WHERE status='scheduled'` is atomic, so it cannot overwrite an `in_progress` visit.

## Risks / Trade-offs
- [No DB unique constraint: two concurrent submissions could still both insert] → the visit row lock in `save` serializes submissions for the same visit.
- [Clients that re-posted results to completed visits now get 400] → documented in the proposal and README.
- [Mocks cannot prove SQL behavior] → tests assert the exact queryset filters and calls; the README Try-it flow covers the end-to-end check with Docker.
