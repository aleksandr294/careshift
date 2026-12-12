# CareShift

CareShift is a service for planning caregiver visits and tracking the duties performed during them.
Caregivers schedule visits for patients, pick duties from a catalogue and record results; a background job
checks scheduled visits; a separate analytics service reports caregiver progress.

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

```
git clone git@github.com:aleksandr294/healthcare.git
cd healthcare
cp infrastructure/docker/.env.example infrastructure/docker/.env   # then edit the values
docker build -f infrastructure/docker/Dockerfile.base -t careshift-base:latest .
docker compose -f infrastructure/docker/docker-compose.yml up --build
```

The repository on GitHub is still named `healthcare`; update the clone URL if it is renamed.

Migrations run on start of the API container. To create demo users (optional):

```
export DEMO_ADMIN_PASSWORD=... DEMO_CAREGIVER_PASSWORD=... DEMO_PATIENT_PASSWORD=...
docker compose -f infrastructure/docker/docker-compose.yml exec \
  -e DEMO_ADMIN_PASSWORD -e DEMO_CAREGIVER_PASSWORD -e DEMO_PATIENT_PASSWORD \
  careshift_app python manage.py seed_demo_data
```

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
