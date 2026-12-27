# careshift_app

Django API and Celery workers of [CareShift](../Readme.md). Product overview, Docker start and environment
variables for the whole system are in the root README.

## Local development

Requirements: Python 3.12, Poetry, Docker (for PostgreSQL).

1. Install dependencies (including dev tools):
   ```
   cd careshift_app
   poetry install
   ```
2. Create `.env` from `.env.example` and fill in the values (`SECRET_KEY` is required).
   `cp .env.example .env`
3. Start PostgreSQL (needs `infrastructure/docker/.env`, see root README):
   ```
   docker compose -f ../infrastructure/docker/docker-compose.local.yaml up -d
   ```
4. Migrate and run:
   ```
   make migrate
   python manage.py runserver
   ```
5. Optional demo users (passwords come from `DEMO_*_PASSWORD` in `.env`):
   ```
   python manage.py seed_demo_data
   ```

Admin: http://127.0.0.1:8000/admin, Swagger: http://127.0.0.1:8000/api/schema/swagger-ui/.
Celery: `make run_celery_worker`, `make run_celery_beat`. Task results are visible in the admin (Task Results).

## Visit API access

Access to `/visits/` is decided by the user's `role` only; `is_staff` / `is_superuser` only control the Django admin.

| Action | patient | caregiver | admin | unknown role / anonymous |
|---|---|---|---|---|
| list, retrieve, duty results | own visits (as patient) | own visits (as caregiver) | denied | denied |
| create, update, partial update, delete, enter duty results | denied | yes | denied | denied |

- The patient of a visit must be a user with the `patient` role.
- Administrators have no visit API rights and manage data through the Django admin.

## Tests

```
pytest
```
No database or broker required.
