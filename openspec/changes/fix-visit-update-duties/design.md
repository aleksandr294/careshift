## Context
`VisitViewSet` maps `update` to `CreateUpdateVisitSerializer`, but `partial_update` falls back to the read serializer `VisitSerializer` (nested duties), so PATCH cannot change duties. `Visit.duties` is a plain M2M to `Duty`; `DutyResult.duty` cascades on delete, so deleting a `Duty` also removes duty results of every visit. The test suite is DB-free (no PostgreSQL in CI or locally); the models use PostgreSQL-only GIN trigram indexes, so a SQLite test database is not an option.

## Goals / Non-Goals
**Goals:** fix the three bugs from the proposal with minimal code; tests that fail before and pass after.

**Non-Goals:** the misnamed `validate_start_datetime` (never called by DRF), other validation rules, a database-backed test setup.

## Decisions
- **End time in `validate`**: compute `end_date_time` once in `validate`, using `attrs` values and falling back to `self.instance` (`start_date_time`, `duties.all()`) when a field is absent. `update` then no longer recomputes it. Alternative (recompute in `update` after saving) keeps two copies of the formula.
- **Link replacement**: `update` pops `duties` (if present), calls `super().update`, then `instance.duties.set(duties)` inside `transaction.atomic()`, and returns the instance. `set` only touches the M2M through table.
- **PATCH routing**: add `"partial_update": CreateUpdateVisitSerializer` to `SERIALIZERS`.
- **Tests**: DB-free with `unittest.mock` — a fake instance whose `duties` manager is a `MagicMock`, `ModelSerializer.update` and `transaction.atomic` patched. They assert `delete` is never called on the duties manager, `set` is called with the new duties, the instance is returned, and partial `validate` uses instance fallbacks. A view-level test checks PATCH uses the write serializer.

## Risks / Trade-offs
- [Mocks cannot prove rows survive in PostgreSQL] → assertions target the exact calls that delete rows (`duties.all().delete()`); the README's Try-it flow against Docker covers the end-to-end check.
