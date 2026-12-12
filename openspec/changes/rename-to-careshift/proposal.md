## Why
The repository looks like a test assignment: legacy test-assignment names, seeded admin/admin accounts, hardcoded secrets, no tests. It should look like a standalone product, CareShift (caregiver visits and duties).

## What Changes
- Rename everything legacy `healthcare*` to `careshift*` (dirs, Django package, DB, compose network, images, pyproject names). Django app labels (`user`, `duty`, `visit`) and table names are unchanged.
- Remove seeded users from migration `user/0002`; add a `seed_demo_data` management command with passwords from the environment.
- Move secrets to `.env` (+ `.env.example`); drop the `SECRET_KEY` default; use one SECRET_KEY for all services.
- Remove `debug_task` and boilerplate comments; rename `user/emums.py` to `enums.py`.
- Move black/ruff/isort/pre-commit to dev dependencies.
- One root README, short per-service READMEs, fixed instructions.
- Add a DB-free pytest suite (permissions, serializers, analytics JWT check).

## Capabilities
### New Capabilities
- `product-hygiene`: naming, secrets handling, demo data and test requirements.

## Impact
All paths, Dockerfiles, compose, nginx, pre-commit, docs. Existing deployments must rename their DB/volumes; the leaked historical SECRET_KEY must be rotated (manual).
