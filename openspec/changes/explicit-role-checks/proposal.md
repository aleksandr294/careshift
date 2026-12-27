# Proposal

## Why

Visit API access is decided by `is_staff`: `IsPatient` means "not staff" and `IsStaff` lumps caregivers and
administrators together. `VisitViewSet.get_queryset` and `CreateUpdateVisitSerializer.validate_patient` rely on
the same flag. So any non-staff user (including a user with an unknown role) acts as a patient, an admin acts as
a caregiver, and a caregiver or admin who is not staff can be booked as a patient. The user already carries an
explicit `role` (`patient`, `caregiver`, `admin`); access decisions should use it.

## What Changes

- Replace the `IsStaff` / `IsPatient` permissions with role-based `IsCaregiver` / `IsPatient` that check
  `user.role` explicitly. **BREAKING** (internal): `IsStaff` is removed.
- Every visit API action gets an explicit role list; actions without an entry fall back to "caregiver or
  patient" instead of "any authenticated user". Users with the `admin` role or an unknown role are denied.
- `VisitViewSet.get_queryset` scopes visits by role: patient → own visits as patient, caregiver → own visits as
  caregiver, anything else → no visits.
- `validate_patient` accepts only users with the `patient` role.
- Admin behaviour in the API is documented: admins have no visit API rights and work through the Django admin.
- Tests cover every role (patient, caregiver, admin, unknown, anonymous) for every visit action.

## Capabilities

### New Capabilities

- `visit-access-control`: who may call each visit API action, which visits each role sees, and which users
  may be the patient of a visit.

### Modified Capabilities

None.

## Impact

- Code: `careshift_app/user/permissions.py`, `careshift_app/visit/views.py`, `careshift_app/visit/serializers.py`.
- Tests: `careshift_app/tests/test_permissions.py`, `careshift_app/tests/test_serializers.py`, new visit view tests.
- Docs: `careshift_app/Readme.md` (API access by role).
- API behaviour: admin users and users with an unknown role get 403 on `/visits/`; caregivers who are not
  `is_staff` can now use caregiver actions; booking a non-patient user as a visit patient is rejected.
- No schema or migration changes; `is_staff` keeps its Django-admin meaning.
