## Purpose
Defines the lifecycle of a visit status: which transitions are allowed, how a caregiver cancels a visit and when the background job marks a visit missed.

## ADDED Requirements

### Requirement: Allowed visit status transitions
A visit SHALL start as `scheduled`. Only these transitions are allowed: `scheduled` to `in_progress`, `completed`, `canceled` or `missed`; `in_progress` to `completed` or `canceled`. `completed`, `canceled` and `missed` are final. Any other change MUST be refused.

#### Scenario: Allowed transition
- **WHEN** a `scheduled` visit gets its first results with a duty not done
- **THEN** its status becomes `in_progress`

#### Scenario: Final status
- **WHEN** something tries to move a `canceled`, `completed` or `missed` visit to another status
- **THEN** the change is refused and the status is unchanged

#### Scenario: No way back to scheduled
- **WHEN** something tries to move an `in_progress` visit to `scheduled` or `missed`
- **THEN** the change is refused

### Requirement: Caregiver cancels a visit
A caregiver SHALL cancel their own visit with POST `/visits/<id>/cancel/`. The visit MUST be `scheduled` or `in_progress`; the response is HTTP 200 with the visit `id` and `status` `canceled`. For a visit in a final status the response is HTTP 400 and the status is unchanged. Patients and other roles get HTTP 403.

#### Scenario: Cancel a scheduled visit
- **WHEN** a caregiver posts to `/visits/<id>/cancel/` for a `scheduled` visit
- **THEN** the response status is 200 and the visit status is `canceled`

#### Scenario: Cancel a completed visit
- **WHEN** a caregiver posts to `/visits/<id>/cancel/` for a `completed` visit
- **THEN** the response status is 400 and the visit stays `completed`

#### Scenario: Patient cannot cancel
- **WHEN** a patient posts to `/visits/<id>/cancel/`
- **THEN** the response status is 403

### Requirement: Visit is missed after its end time
The periodic background job SHALL mark a visit `missed` only when its status is `scheduled` and its end time is in the past. It MUST NOT change visits whose end time has not passed or whose status is not `scheduled`.

#### Scenario: Visit has started but not ended
- **WHEN** the job runs after a scheduled visit's start time but before its end time
- **THEN** the visit stays `scheduled`

#### Scenario: Visit has ended without results
- **WHEN** the job runs after a scheduled visit's end time
- **THEN** the visit becomes `missed`

#### Scenario: Visit in progress is never missed
- **WHEN** the job runs after an `in_progress` visit's end time
- **THEN** the visit stays `in_progress`
