# Design

## Context

`user/permissions.py` has `IsStaff` (`is_staff`) and `IsPatient` (`not is_staff`). `VisitViewSet` maps each
action to these in `PERMISSIONS`; `retrieve` and other unlisted actions fall back to `IsAuthenticated`.
`get_queryset` and `validate_patient` also branch on `is_staff`. `User.role` is a `TextChoices` field
(`UserRoleChoices`). Tests run offline (no database), so checks must be testable with unsaved model instances.

## Goals / Non-Goals

**Goals:**
- One role check helper used by all permission classes; deny by default.
- Explicit permission entry for every visit action, including `retrieve`.

**Non-Goals:**
- Changing `/users/` and `/duties/` list endpoints (they do not use `is_staff`; they stay `IsAuthenticated`).
- Giving admins any visit API rights, or changing the Django admin.
- Changing `is_staff` semantics, the user model or migrations.

## Decisions

- **Role permission base class.** `HasRole` with an `allowed_roles` tuple; `IsPatient` and `IsCaregiver`
  subclass it. `has_permission` returns `True` only for an authenticated user whose `role` is in
  `allowed_roles`. Read via `getattr(user, "role", None)` so anonymous or malformed users are denied.
  Alternative: inline role comparisons in each class — rejected, duplicates the deny-by-default logic.
- **No `IsAdmin` / `IsStaff` permission.** Admins have no API rights by design, so a permission for them would be
  unused. `IsStaff` is removed rather than redefined, to avoid its old meaning leaking back in.
- **Fallback for unlisted actions** becomes `IsCaregiver | IsPatient` (not `IsAuthenticated`), so admins and
  unknown roles are denied even on actions not listed (e.g. `metadata`).
- **`get_queryset`** branches on role: patient → `filter(patient=user)`, caregiver → `filter(caregiver=user)`,
  else `queryset.none()`. Deny-by-default also protects schema generation with an anonymous user.
- **`validate_patient`** checks `value.role != UserRoleChoices.PATIENT`.

## Risks / Trade-offs

- [Existing caregivers created with `is_staff=False` gain caregiver rights; patients with `is_staff=True` lose
  them] → Intended: the role is the source of truth. Demo data already sets roles correctly.
- [Admins who used the API as caregivers lose access] → Documented in the README; they use the Django admin.
