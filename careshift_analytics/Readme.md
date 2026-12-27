# careshift_analytics

FastAPI analytics service of [CareShift](../Readme.md). It reads the API database and validates JWTs issued by
`careshift_app`. Product overview and Docker start are in the root README.

## Local development

Requirements: Python 3.12, Poetry, a running PostgreSQL with migrations applied by `careshift_app`.

1. ```
   cd careshift_analytics
   poetry install
   ```
2. Create `.env` from `.env.example`. `SECRET_KEY` must equal the one of `careshift_app`.
3. Run:
   ```
   uvicorn main:app --port 10000
   ```
   Swagger: http://127.0.0.1:10000/docs

## Caregiver progress

`GET /analytics/caregivers/progress` (caregiver role only) shows the work the current caregiver still has to do:

```json
{"visit_count": 2, "duty_count": 5}
```

| Field | Meaning |
|---|---|
| `visit_count` | Number of the caregiver's visits with status `scheduled` or `in_progress` and an empty `archived_stamp`. |
| `duty_count` | Number of duties of those visits (the visit-duty link `visits_duties`) that have no non-archived `done` result in that visit. A duty without any result counts as remaining. A duty is counted at most once per visit, however many results it has. |

`completed`, `canceled`, `missed` and archived visits are not counted. A caregiver without such visits gets
`0` for both fields.

## Tests

```
pytest
```
No database required.
