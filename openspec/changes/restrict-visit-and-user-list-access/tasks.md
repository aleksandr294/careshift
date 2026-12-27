# Tasks

## 1. Visit access tests

- [x] 1.1 Add an in-memory visit queryset fake and request helpers in `careshift_app/tests/test_visit_access.py`; verify with `pytest tests/test_visit_access.py`
- [x] 1.2 Test that a patient's list contains only own visits, and that retrieve and duty-results of another patient's visit return 404; verify with pytest
- [x] 1.3 Test that a patient gets 403 on update, partial update, destroy and enter-duty-results; verify with pytest
- [x] 1.4 Test that a caregiver's list contains only assigned visits, that retrieve, update, destroy, duty-results and enter-duty-results of another caregiver's visit return 404 without changes, and that own visit retrieve/duty-results return 200; verify with pytest

## 2. Patient list access

- [x] 2.1 Use `IsStaff` on `PatientApiView` in `careshift_app/user/views.py`; verify with the tests in 2.2
- [x] 2.2 Add `careshift_app/tests/test_user_access.py`: patient gets 403, caregiver gets 200, anonymous gets 401 on `/users/patients/`, caregivers list stays available; verify with pytest

## 3. Checks

- [x] 3.1 Run `pytest`, `ruff check .` and `black --check .` in `careshift_app` and verify they pass
