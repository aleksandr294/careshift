# CareShift

CareShift helps caregivers plan visits to patients and keep a record of the duties done on each visit.

## Overview

**Who uses it**

- **Caregiver** - plans visits for patients, chooses duties from a catalogue and records which duties were done.
- **Patient** - sees the visits planned for them and their duty results.
- **Administrator** - manages users and data through the Django admin.

**How it works**

1. A user signs in and receives a JWT token.
2. A caregiver creates a visit for a patient with a start time and a list of duties; the end time is calculated from the duty durations and the visit starts as "scheduled".
3. A background job runs every minute and marks scheduled visits whose end time has passed as "missed".
4. The caregiver records each duty as done or not done (sending a duty again updates its result); the visit becomes "in_progress", and "completed" once every duty of the visit is done. A caregiver can also cancel a scheduled or in-progress visit.
5. Patients and caregivers browse their visits and duty results through the API.
6. A separate analytics service reads the shared database and reports caregiver progress.

## Tech highlights

- Django REST API with JWT authentication, role-based permissions and OpenAPI documentation.
- Celery worker and beat with RabbitMQ for the periodic visit check.
- Read-only FastAPI analytics service that validates the same JWT.
- PostgreSQL storage, with nginx as a single entry point for both services.
- Docker Compose setup and offline pytest tests for both services.

## Architecture

| Service | Directory | Stack | Role |
|---|---|---|---|
| API | `careshift_app` | Django, DRF, JWT | Users, duties, visits, Django admin, OpenAPI |
| Workers | `careshift_app` | Celery worker + beat, RabbitMQ | Scheduled visit checks |
| Analytics | `careshift_analytics` | FastAPI, SQLAlchemy (async) | Read-only aggregated data |
| Gateway | `infrastructure/nginx` | nginx | `/` -> API, `/analytics/` -> analytics |
| Storage | | PostgreSQL | Shared database (the API owns migrations) |

The analytics service validates the JWT issued by the API, so both must use the **same `SECRET_KEY`**.

Details of each service: [careshift_app](careshift_app/Readme.md), [careshift_analytics](careshift_analytics/Readme.md).

## Quick start (Docker)

Requirements: Docker with the compose plugin.

1. Clone the repository.

   ```
   git clone git@github.com:aleksandr294/careshift.git
   cd careshift
   ```

2. Create the environment file, then replace every `change-me` value in it.

   ```
   cp infrastructure/docker/.env.example infrastructure/docker/.env
   ```

3. Build the base image shared by both services.

   ```
   docker build -f infrastructure/docker/Dockerfile.base -t careshift-base:latest .
   ```

4. Start all services. Migrations run when the API container starts.

   ```
   docker compose -f infrastructure/docker/docker-compose.yml up --build
   ```

5. Create the demo users (optional, needed for [Try it](#try-it)).

   ```
   export DEMO_ADMIN_PASSWORD=... DEMO_CAREGIVER_PASSWORD=... DEMO_PATIENT_PASSWORD=...
   docker compose -f infrastructure/docker/docker-compose.yml exec \
     -e DEMO_ADMIN_PASSWORD -e DEMO_CAREGIVER_PASSWORD -e DEMO_PATIENT_PASSWORD \
     careshift_app python manage.py seed_demo_data
   ```

## Try it

`seed_demo_data` creates three users: `admin@example.com`, `caregiver@example.com` and `patient@example.com`,
with the passwords from the `DEMO_*_PASSWORD` variables. The duty catalogue (`Duty #1` ... `Duty #9`) is created by a migration.
All requests go through nginx at `http://localhost`.

1. Sign in as the caregiver. The response holds `access` and `refresh` tokens.

   ```
   curl -X POST http://localhost/login/ -H "Content-Type: application/json" \
     -d '{"email": "caregiver@example.com", "password": "<DEMO_CAREGIVER_PASSWORD>"}'
   export TOKEN=<access>
   ```

2. Look up the patient `id` and the duty `id`s.

   ```
   curl http://localhost/users/patients/ -H "Authorization: Bearer $TOKEN"
   curl http://localhost/duties/ -H "Authorization: Bearer $TOKEN"
   ```

3. Create a visit with a future start time. The caregiver is taken from the token.

   ```
   curl -X POST http://localhost/visits/ -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
     -d '{"patient": <patient_id>, "duties": [<duty_id>, <duty_id>], "start_date_time": "2030-01-01T10:00:00Z", "description": "Morning visit"}'
   ```

4. Find the visit `id` in the list of the caregiver's visits.

   ```
   curl http://localhost/visits/ -H "Authorization: Bearer $TOKEN"
   ```

5. Record the duty results (`done` or `not_done`) and read them back. Sending a duty again updates its result.

   ```
   curl -X POST http://localhost/visits/<visit_id>/enter-duty-results/ -H "Authorization: Bearer $TOKEN" \
     -H "Content-Type: application/json" \
     -d '[{"duty_id": <duty_id>, "status": "done"}, {"duty_id": <duty_id>, "status": "not_done"}]'
   curl http://localhost/visits/<visit_id>/duty-results/ -H "Authorization: Bearer $TOKEN"
   ```

6. View the caregiver progress from the analytics service. The response holds `visit_count` and `duty_count`.

   ```
   curl http://localhost/analytics/caregivers/progress -H "Authorization: Bearer $TOKEN"
   ```

Signed in as `patient@example.com`, the same `GET /visits/` and `GET /visits/<visit_id>/duty-results/` show the patient's side.

## Environment variables

`infrastructure/docker/.env` (see `.env.example`):

| Variable | Purpose |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | PostgreSQL credentials |
| `RABBITMQ_USER`, `RABBITMQ_PASSWORD` | RabbitMQ credentials |
| `SECRET_KEY` | Django secret and JWT signing key, shared by API and analytics. Required, no default |

For local development each service has its own `.env.example`. `DEMO_*_PASSWORD` are read only by `seed_demo_data`.

## API

| URL | Description |
|---|---|
| `http://localhost/admin/` | Django admin |
| `http://localhost/api/schema/swagger-ui/` | OpenAPI (API) |
| `POST /login/`, `/token/refresh/`, `/token/verify/` | JWT |
| `/visits/`, `/duties/`, `/users/patients/`, `/users/caregivers/` | Resources |
| `http://localhost/analytics/docs` | OpenAPI (analytics), e.g. `GET /analytics/caregivers/progress` |

## Tests and linters

```
cd careshift_app && poetry install && poetry run pytest && poetry run ruff check .
cd careshift_analytics && poetry install && poetry run pytest && poetry run ruff check .
```

Tests need neither a database nor a broker. Linters are also run by `pre-commit run --all-files`.
