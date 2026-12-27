## Purpose
Defines how a caregiver updates an existing visit (full and partial update) and how that update affects the visit's duties, the shared duty catalogue and other visits' duty results.

## ADDED Requirements

### Requirement: Visit update keeps the duty catalogue intact
Updating a visit's duties SHALL only change which duties are linked to that visit. It MUST NOT delete any duty from the catalogue and MUST NOT delete duty results of any visit.

#### Scenario: PUT replaces the visit's duties
- **WHEN** a caregiver sends PUT `/visits/<id>/` with a new list of duties
- **THEN** the visit is linked to exactly the new duties
- **AND** every duty of the catalogue still exists
- **AND** duty results of other visits still exist

#### Scenario: PATCH replaces the visit's duties
- **WHEN** a caregiver sends PATCH `/visits/<id>/` with only `duties`
- **THEN** the visit is linked to exactly the new duties and no duty or other visit's duty result is deleted

### Requirement: Visit update responds with success
A valid PUT or PATCH on a visit SHALL respond with HTTP 200 and the updated visit data.

#### Scenario: Successful PUT
- **WHEN** a caregiver sends a valid PUT for their visit
- **THEN** the response status is 200

#### Scenario: Successful PATCH
- **WHEN** a caregiver sends a valid PATCH for their visit
- **THEN** the response status is 200

### Requirement: Partial visit update
A PATCH SHALL accept any subset of `patient`, `duties`, `start_date_time` and `description`. Fields that are not sent keep their current values, and the visit end time SHALL be recalculated from the resulting start time and duties.

#### Scenario: PATCH description only
- **WHEN** a caregiver sends PATCH with only `description`
- **THEN** the description changes, duties and start time are unchanged and the end time equals start time plus the durations of the current duties

#### Scenario: PATCH start time only
- **WHEN** a caregiver sends PATCH with only `start_date_time`
- **THEN** the end time equals the new start time plus the durations of the visit's current duties

#### Scenario: PATCH duties only
- **WHEN** a caregiver sends PATCH with only `duties`
- **THEN** the end time equals the current start time plus the durations of the new duties
