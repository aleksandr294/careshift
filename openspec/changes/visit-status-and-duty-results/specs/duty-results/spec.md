## Purpose
Defines how a caregiver records the result of each duty of a visit, which result values are accepted, what a repeated submission does and how recorded results change the visit status.

## ADDED Requirements

### Requirement: Duty result status is limited to known values
The `status` of each submitted duty result SHALL be one of `done` or `not_done`. A request containing any other value MUST be rejected with HTTP 400 and MUST NOT store any result or change the visit status.

#### Scenario: Unknown status value
- **WHEN** a caregiver posts `[{"duty_id": <id>, "status": "finished"}]` to `/visits/<id>/enter-duty-results/`
- **THEN** the response status is 400 and no result is stored

#### Scenario: Empty status value
- **WHEN** a caregiver posts a result with `"status": ""`
- **THEN** the response status is 400

#### Scenario: Known status values
- **WHEN** a caregiver posts results with `"status": "done"` and `"status": "not_done"` for duties of the visit
- **THEN** both results are accepted

### Requirement: Repeated submission updates the result
A visit SHALL have at most one active result per duty. Submitting a result for a duty that already has a result on that visit MUST update the stored status instead of creating another result.

#### Scenario: Re-sending a result
- **WHEN** a caregiver posts `not_done` for a duty and later posts `done` for the same duty of the same visit
- **THEN** the visit has exactly one result for that duty and its status is `done`

#### Scenario: Results of other duties are kept
- **WHEN** a caregiver posts a result for duty A and later posts a result only for duty B
- **THEN** the result for duty A is unchanged

### Requirement: Invalid duty results are rejected
A submission MUST be rejected with HTTP 400 when it names a duty that is not part of the visit or names the same duty more than once.

#### Scenario: Duty not in the visit
- **WHEN** a caregiver posts a result for a duty that is not linked to the visit
- **THEN** the response status is 400

#### Scenario: Duplicate duty in one request
- **WHEN** a caregiver posts two results for the same duty in one request
- **THEN** the response status is 400

### Requirement: Visit completes only when every duty is done
After results are stored the visit SHALL become `completed` when every duty linked to the visit has a `done` result, and `in_progress` otherwise.

#### Scenario: Partial results
- **WHEN** a visit has duties A and B and a caregiver posts only `done` for A
- **THEN** the visit status is `in_progress`

#### Scenario: A duty not done
- **WHEN** a caregiver posts `done` for A and `not_done` for B
- **THEN** the visit status is `in_progress`

#### Scenario: All duties done
- **WHEN** every duty of the visit has a `done` result after the submission
- **THEN** the visit status is `completed`

#### Scenario: Completed through a later submission
- **WHEN** a visit is `in_progress` with `done` for A and `not_done` for B and the caregiver posts `done` for B
- **THEN** the visit status is `completed`

### Requirement: Results only for an open visit
Duty results SHALL be accepted only while the visit is `scheduled` or `in_progress`. For a `completed`, `canceled` or `missed` visit the request MUST be rejected with HTTP 400 and nothing is stored.

#### Scenario: Results for a missed visit
- **WHEN** a caregiver posts results for a `missed` visit
- **THEN** the response status is 400 and the visit status stays `missed`

#### Scenario: Results for a completed visit
- **WHEN** a caregiver posts results for a `completed` visit
- **THEN** the response status is 400
