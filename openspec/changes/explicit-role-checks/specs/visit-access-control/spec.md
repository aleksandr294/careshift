# Spec Delta

## Purpose

Defines which user roles may use each visit API action, which visits each role can see, and which users may be
booked as the patient of a visit.

## ADDED Requirements

### Requirement: Role-based access decisions
Visit API access decisions SHALL be based only on the user's `role` (`patient`, `caregiver`, `admin`) and SHALL
NOT depend on `is_staff` or `is_superuser`.

#### Scenario: Staff flag does not grant caregiver access
- **WHEN** a user with role `patient` and `is_staff=True` creates a visit
- **THEN** the request is denied

#### Scenario: Caregiver without staff flag
- **WHEN** a user with role `caregiver` and `is_staff=False` creates a visit
- **THEN** the permission check passes

### Requirement: Caregiver actions
Only users with role `caregiver` SHALL create, update, partially update, delete visits and enter duty results.

#### Scenario: Caregiver manages visits
- **WHEN** a caregiver calls create, update, partial update, destroy or enter duty results
- **THEN** the permission check passes

#### Scenario: Patient cannot manage visits
- **WHEN** a patient calls create, update, partial update, destroy or enter duty results
- **THEN** the request is denied

### Requirement: Read actions
Users with role `caregiver` or `patient` SHALL list visits, retrieve a visit and read its duty results.

#### Scenario: Patient and caregiver read visits
- **WHEN** a patient or a caregiver calls list, retrieve or duty results
- **THEN** the permission check passes

### Requirement: Admin and unknown roles have no visit API access
Users with role `admin`, users with any role outside `patient`/`caregiver`/`admin`, and anonymous users SHALL be
denied every visit API action. Administrators manage visits through the Django admin.

#### Scenario: Admin is denied
- **WHEN** a user with role `admin` calls any visit API action
- **THEN** the request is denied

#### Scenario: Unknown role is denied
- **WHEN** a user whose role is not `patient`, `caregiver` or `admin` calls any visit API action
- **THEN** the request is denied

### Requirement: Visits are scoped by role
A patient SHALL see only visits where they are the patient; a caregiver SHALL see only visits where they are the
caregiver; any other user SHALL see no visits.

#### Scenario: Patient scope
- **WHEN** a patient lists visits
- **THEN** only visits whose patient is that user are returned

#### Scenario: Caregiver scope
- **WHEN** a caregiver lists visits
- **THEN** only visits whose caregiver is that user are returned

#### Scenario: Other roles see nothing
- **WHEN** visits are queried for an admin or a user with an unknown role
- **THEN** no visits are returned

### Requirement: Visit patient must have the patient role
Creating or updating a visit SHALL accept as `patient` only a user with role `patient`.

#### Scenario: Non-patient rejected
- **WHEN** the visit patient is a user with role `caregiver`, `admin` or an unknown role
- **THEN** validation fails with "The user must be a patient"

#### Scenario: Patient accepted
- **WHEN** the visit patient is a user with role `patient`, regardless of `is_staff`
- **THEN** validation passes
