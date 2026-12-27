# Spec Delta

## Purpose

Defines what `GET /analytics/caregivers/progress` reports to a caregiver: how much of their planned work is still left,
as a number of open visits and a number of remaining duties.

## ADDED Requirements

### Requirement: Response format
The endpoint SHALL respond to an authenticated caregiver with a JSON object holding exactly two integer fields,
`visit_count` and `duty_count`, computed only from that caregiver's visits.

#### Scenario: Caregiver gets only own figures
- **WHEN** two caregivers both have open visits and one of them calls the endpoint
- **THEN** the figures count only the visits and duties of the calling caregiver

#### Scenario: Caregiver without visits
- **WHEN** a caregiver with no visits calls the endpoint
- **THEN** the response is `{"visit_count": 0, "duty_count": 0}`

### Requirement: Open visit count
`visit_count` SHALL be the number of the caregiver's visits whose status is `scheduled` or `in_progress` and whose
`archived_stamp` is empty. Visits with status `completed`, `canceled` or `missed`, and archived visits, MUST NOT be
counted.

#### Scenario: Visits of every status
- **WHEN** the caregiver has one non-archived visit of each status `scheduled`, `in_progress`, `completed`, `canceled`
  and `missed`
- **THEN** `visit_count` is 2

#### Scenario: Archived open visit
- **WHEN** the caregiver has a `scheduled` visit with a non-empty `archived_stamp`
- **THEN** that visit is not counted

### Requirement: Remaining duty count
`duty_count` SHALL be the number of duties linked to the open visits counted in `visit_count` for which that visit has
no non-archived result with status `done`. A duty with no result, only `not_done` results, or only archived `done`
results counts as remaining. Duties of visits not counted in `visit_count` MUST NOT be counted.

#### Scenario: Visit without results
- **WHEN** an open visit has three linked duties and no results
- **THEN** the visit contributes 3 to `duty_count`

#### Scenario: Partially done visit
- **WHEN** an open visit has three linked duties, one with a `done` result and one with a `not_done` result
- **THEN** the visit contributes 2 to `duty_count`

#### Scenario: Archived done result
- **WHEN** the only `done` result of a duty in an open visit is archived
- **THEN** that duty counts as remaining

#### Scenario: Duties of closed visits
- **WHEN** a `completed`, `canceled`, `missed` or archived visit has duties without a `done` result
- **THEN** those duties are not counted

### Requirement: A duty counts once per visit
Each duty SHALL be counted at most once per visit, regardless of how many results it has in that visit.

#### Scenario: Several results for one duty
- **WHEN** a duty of an open visit has two `not_done` results
- **THEN** that duty adds 1 to `duty_count`
