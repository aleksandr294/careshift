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

## Tests

```
pytest
```
No database required.
