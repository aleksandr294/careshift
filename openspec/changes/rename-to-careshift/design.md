## Decisions
- Names: `careshift_app`, `careshift_analytics`, Django package `careshift`, DB `careshift_db`, image `careshift-base`, compose project `careshift`.
- Secrets: compose reads `infrastructure/docker/.env` (git-ignored) via `${VAR:?}` interpolation; `.env.example` holds placeholders only.
- Demo data: `python manage.py seed_demo_data` reads `DEMO_ADMIN_PASSWORD`, `DEMO_CAREGIVER_PASSWORD`, `DEMO_PATIENT_PASSWORD`; fails if missing. Migration 0002 becomes a no-op (kept for history compatibility).
- Tests: pytest, no DB/broker; use SimpleTestCase-style objects and `APIRequestFactory`.
