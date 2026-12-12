## ADDED Requirements
### Requirement: Product naming
The repository SHALL use the name CareShift and SHALL NOT contain the legacy test-assignment names.

#### Scenario: No legacy names
- **WHEN** `a case-insensitive grep for legacy names runs
- **THEN** nothing is found

### Requirement: No committed secrets
The repository SHALL contain no passwords or secret keys except placeholders in `.env.example`, and SECRET_KEY SHALL have no default.

#### Scenario: Missing SECRET_KEY
- **WHEN** Django starts without SECRET_KEY
- **THEN** it fails with an error

### Requirement: Demo data on demand
Migrations SHALL NOT create users; a `seed_demo_data` command SHALL create demo users with passwords from the environment.

#### Scenario: Missing password
- **WHEN** the command runs without a demo password variable
- **THEN** it fails without creating users

### Requirement: Offline tests
The repository SHALL include pytest tests needing no database or broker.

#### Scenario: Run tests
- **WHEN** pytest runs in each service
- **THEN** tests pass
