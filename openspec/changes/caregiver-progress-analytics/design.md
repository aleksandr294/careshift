# Design

## Context

The analytics service maps the tables owned by `careshift_app` with its own SQLAlchemy models. Checked against the
Django models and migrations:

- visits: table `visits` (`id`, `caregiver_id`, `status`, `archived_stamp`, ...).
- duty results: table `duty_results` (`id`, `visit_id`, `duty_id`, `status`, `archived_stamp`, ...).
- visit-duty link: `Visit.duties` is a `ManyToManyField` with no explicit table, so Django names it
  `visits_duties` (`<db_table>_<field>`) with columns `id`, `visit_id`, `duty_id` and a unique `(visit_id, duty_id)`.
- users: `users`; duties: `duties`.

The analytics models currently lack `archived_stamp`, have no model for the link table and point their foreign keys at
non-existent tables (`user`, `visit`, `duty`). Tests run without a database, and no async SQLite driver is installed.

## Goals / Non-Goals

**Goals:** a single query that matches the spec; tests that execute it on real rows.

**Non-Goals:** schema or status changes, changes to `careshift_app`, other analytics fields.

## Decisions

- **Count duties from the link table, not from results.** Remaining duties are rows of `visits_duties` joined to the
  open visits, filtered with `NOT EXISTS` a non-archived `done` result for the same `(visit_id, duty_id)`. Joining the
  results instead would multiply rows when a duty has several results and would miss duties without results. The
  unique link row guarantees that a duty counts once per visit.
- **Two scalar subqueries in one `SELECT`.** `visit_count` and `duty_count` are independent counts, so each is a
  scalar subquery; the outer select always returns exactly one row, which gives zeros for a caregiver without visits.
- **Query built by a separate function.** `build_caregiver_progress_query(caregiver_id)` returns the `Select`; the
  repository method only executes it. The method no longer takes status parameters: the open statuses are part of the
  definition, not a caller choice.
- **Tests on in-memory SQLite with the standard library driver.** Tests create the tables with DDL that mirrors the
  Django migrations and run the query through a small async wrapper around a synchronous SQLAlchemy connection, so the
  repository method itself is exercised without adding `aiosqlite` or a PostgreSQL server. The query uses only portable
  constructs (`COUNT`, `IN`, `IS NULL`, `NOT EXISTS`).
- **Fix the model mapping.** Add `archived_stamp` to `Visit` and `DutyResult`, add a `VisitDuty` model for
  `visits_duties`, and point foreign keys at `users`, `visits` and `duties`. These are metadata changes only.

## Risks / Trade-offs

- [SQLite differs from PostgreSQL] → the query uses only standard SQL; the compiled PostgreSQL SQL is also checked in a
  test for the expected tables and conditions.
- [Link table name derived from Django defaults] → verified against `Visit.duties` and the migration; recorded above.
