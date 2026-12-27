# Tasks

## 1. Role permissions

- [x] 1.1 Replace `IsStaff`/`IsPatient` in `user/permissions.py` with role-based `HasRole`, `IsPatient`, `IsCaregiver`; rewrite `tests/test_permissions.py` for patient, caregiver, admin, unknown role and anonymous users and verify with pytest

## 2. Visit API

- [x] 2.1 Give every `VisitViewSet` action (including `retrieve`) an explicit role list, set the fallback to caregiver-or-patient, and add tests for every role × action in `tests/test_visit_views.py`; verify with pytest
- [x] 2.2 Scope `VisitViewSet.get_queryset` by role (patient, caregiver, else none) and cover each role in `tests/test_visit_views.py`; verify with pytest
- [x] 2.3 Make `validate_patient` accept only role `patient` and update `tests/test_serializers.py` for each role; verify with pytest

## 3. Documentation and checks

- [x] 3.1 Document visit API access per role (admin works via Django admin) in `careshift_app/Readme.md`
- [x] 3.2 Verify no API access decision uses `is_staff` (grep in `careshift_app` outside models/admin/seed) and run pytest, ruff, black and isort checks
