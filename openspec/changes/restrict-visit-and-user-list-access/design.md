# Design

## Context

`VisitViewSet.get_queryset` filters visits by `patient` for non-staff users and by `caregiver` for staff users, and
`PERMISSIONS` limits `update`, `partial_update`, `destroy` and `enter_duty_results` to staff. `retrieve` falls back to
`IsAuthenticated`. Object lookups go through the filtered queryset, so a visit outside it is a 404.
`PatientApiView` uses `IsAuthenticated`. The test suite must run without a database or broker (see
`careshift_app/Readme.md`).

## Goals / Non-Goals

**Goals:**
- Lock the existing visit scoping in with tests that go through the real view, router and permission code.
- Close the patient list to patients.

**Non-Goals:**
- No change to `/users/caregivers/`, to visit scoping logic or to admin behaviour.
- No test database setup.

## Decisions

- **Permission for the patient list**: reuse the existing `IsStaff` permission on `PatientApiView`. Caregivers are
  staff in this project, so they keep access; patients get 403, anonymous users get 401 from JWT authentication.
  Alternative: a role-based `IsCaregiver` check — rejected, the rest of the API already uses `is_staff` for the
  caregiver role and admins must keep access.
- **Offline view tests**: call the views through `APIRequestFactory` with `force_authenticate`, and replace the view
  `queryset` with a small in-memory fake that supports `all`, `filter` (by `patient`/`caregiver`), `get` and
  iteration and exposes `model = Visit`. The real `get_queryset`, permission and `get_object` code then runs and a
  missing visit raises `Visit.DoesNotExist`, which DRF turns into 404. The view's filter backends are disabled in
  these tests because django-filter only accepts real QuerySets; query-string filtering is not part of the scoping. Serializers that touch the database (`list`,
  `duty_results`) are patched with a lightweight serializer returning ids, so the tests check which visits come
  back, not their representation. Alternative: a SQLite test database — rejected, models use PostgreSQL GIN
  trigram indexes and the suite is documented as database-free.
- **Django test classes**: the new tests are `django.test.SimpleTestCase` classes (patches in `setUp`, cases via
  `subTest`) rather than pytest fixtures and parametrize, following review. `SimpleTestCase` also blocks any
  accidental database query. They run under both `pytest` and `manage.py test`.
- **Foreign-visit writes**: the tests assert both the status code and that no write method on the fake/visit was
  called (e.g. `delete`/`save` mocks), so a 404 really means nothing changed.

## Risks / Trade-offs

- [The fake queryset may drift from Django's API] → Keep it minimal, only the calls the view makes; a missing method
  fails loudly with `AttributeError`.
- [Clients using a patient token on `/users/patients/` break] → Intended; the README flow uses a caregiver token.
