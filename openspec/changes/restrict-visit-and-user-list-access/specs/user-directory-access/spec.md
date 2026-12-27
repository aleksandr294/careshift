# Spec Delta

## Purpose

Defines who may browse the patient directory, so that patients' personal data is only visible to the staff who need it.

## ADDED Requirements

### Requirement: Patient list is limited to caregivers
`GET /users/patients/` SHALL be available to caregivers (staff) and SHALL be refused to patients with 403 Forbidden
and to anonymous users with 401 Unauthorized.

#### Scenario: Caregiver lists patients
- **WHEN** a caregiver requests the patient list
- **THEN** the response is 200 OK with the patients

#### Scenario: Patient lists patients
- **WHEN** a patient requests the patient list
- **THEN** the response is 403 Forbidden and no patient data is returned

#### Scenario: Anonymous user lists patients
- **WHEN** an unauthenticated request asks for the patient list
- **THEN** the response is 401 Unauthorized
