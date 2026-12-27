# Proposal

## Why

Visits are scoped to the requesting patient or caregiver, but nothing tests that scoping, so a regression would leak
other people's visits unnoticed. In addition, `/users/patients/` is open to any authenticated user, so a patient can
read the e-mail addresses and names of every other patient.

## What Changes

- Add offline tests for visit access: `list`, `retrieve`, `update`, `destroy`, `duty-results` and
  `enter-duty-results` requested by a patient or caregiver who does not own the visit.
- Restrict `GET /users/patients/` to caregivers (staff). Patients receive `403 Forbidden`. **BREAKING** for any
  client that called this endpoint with a patient token.
- Add tests for the patient list access.
- `/users/caregivers/` is not changed.

## Capabilities

### New Capabilities
- `visit-access`: which visits a patient or caregiver can list, read, change, delete and record results for.
- `user-directory-access`: who may list patients through the user directory endpoints.

### Modified Capabilities

## Impact

- `careshift_app/user/views.py` (permission of the patient list view).
- New tests in `careshift_app/tests/`.
- API: `GET /users/patients/` returns 403 for patients.
