# Spec Delta

## Purpose

Defines which visits a patient or a caregiver can see and act on, so that nobody reaches a visit they are not part of.

## ADDED Requirements

### Requirement: Patient sees only own visits
The visit list, visit detail and visit duty results SHALL only include visits where the requesting patient is the
patient. A visit of another patient SHALL be answered with 404 Not Found.

#### Scenario: Patient lists visits
- **WHEN** a patient requests the visit list
- **THEN** only visits where that patient is the patient are returned

#### Scenario: Patient opens another patient's visit
- **WHEN** a patient requests the detail of a visit that belongs to another patient
- **THEN** the response is 404 Not Found

#### Scenario: Patient reads another patient's duty results
- **WHEN** a patient requests the duty results of a visit that belongs to another patient
- **THEN** the response is 404 Not Found

### Requirement: Patient cannot change visits
Updating, deleting and entering duty results for a visit SHALL be refused to patients with 403 Forbidden.

#### Scenario: Patient changes a visit
- **WHEN** a patient sends an update, delete or enter-duty-results request for any visit
- **THEN** the response is 403 Forbidden

### Requirement: Caregiver works only with assigned visits
A caregiver SHALL only list, read, update, delete, read duty results of and enter duty results for visits assigned to
that caregiver. A visit assigned to another caregiver SHALL be answered with 404 Not Found.

#### Scenario: Caregiver lists visits
- **WHEN** a caregiver requests the visit list
- **THEN** only visits assigned to that caregiver are returned

#### Scenario: Caregiver acts on another caregiver's visit
- **WHEN** a caregiver sends a detail, update, delete, duty-results or enter-duty-results request for a visit assigned to another caregiver
- **THEN** the response is 404 Not Found and the visit is not changed
