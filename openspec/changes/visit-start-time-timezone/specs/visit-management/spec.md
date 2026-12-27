## ADDED Requirements

### Requirement: Visit cannot start in the past
Creating or updating a visit SHALL reject a `start_date_time` earlier than the current moment with HTTP 400 and a validation error on the `start_date_time` field. A start time in the future SHALL be accepted.

#### Scenario: Create a visit in the past
- **WHEN** a caregiver sends POST `/visits/` with a `start_date_time` earlier than now
- **THEN** the response status is 400
- **AND** the response body has an error for `start_date_time`
- **AND** no visit is created

#### Scenario: PATCH a visit to a past start time
- **WHEN** a caregiver sends PATCH `/visits/<id>/` with only a `start_date_time` earlier than now
- **THEN** the request is rejected with a validation error on `start_date_time`

#### Scenario: Create a visit in the future
- **WHEN** a caregiver sends a visit with a `start_date_time` later than now and otherwise valid data
- **THEN** no validation error is reported for `start_date_time`

### Requirement: Start time with any UTC offset
The API SHALL accept `start_date_time` with any UTC offset (`Z`, `+HH:MM`, `-HH:MM`) and SHALL treat values that denote the same instant identically: they are stored as the same UTC moment, give the same end time, and get the same past/future decision. The past check SHALL compare instants, not the local wall-clock time of the offset.

#### Scenario: Same instant, different offsets
- **WHEN** a visit is sent with `2030-01-01T12:00:00+03:00`, and another with `2030-01-01T09:00:00Z`, and another with `2030-01-01T04:00:00-05:00`
- **THEN** all three are validated to the same start time `2030-01-01T09:00:00Z` and the same end time

#### Scenario: Past instant written with a positive offset
- **WHEN** the start time is one hour before now, written with an offset whose wall-clock time is later than the current UTC wall-clock time
- **THEN** the start time is rejected as in the past

#### Scenario: Future instant written with a negative offset
- **WHEN** the start time is one hour after now, written with an offset whose wall-clock time is earlier than the current UTC wall-clock time
- **THEN** the start time is accepted

### Requirement: Visit list date filter covers whole UTC days
The visit list `date` filter (`date_after`, `date_before`, as dates `YYYY-MM-DD`) SHALL interpret each date as a whole day in the project time zone (UTC): `date_after=D` starts at `D 00:00:00` UTC and `date_before=D` ends at `D 23:59:59.999999` UTC. A visit SHALL match when its time span overlaps the requested range, including a visit that crosses midnight into or out of the range.

#### Scenario: One-day range
- **WHEN** the list is requested with `date_after=2030-01-01&date_before=2030-01-01`
- **THEN** visits that end at or after `2030-01-01T00:00:00Z` and start at or before `2030-01-01T23:59:59.999999Z` are returned

#### Scenario: Only a start date
- **WHEN** the list is requested with only `date_after=2030-01-01`
- **THEN** visits that end at or after `2030-01-01T00:00:00Z` are returned

#### Scenario: Only an end date
- **WHEN** the list is requested with only `date_before=2030-01-01`
- **THEN** visits that start at or before `2030-01-01T23:59:59.999999Z` are returned
