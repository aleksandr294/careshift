# Spec Delta

## Purpose
The root README lets a reader quickly understand what CareShift is and how to get it.

## ADDED Requirements

### Requirement: Overview section
`Readme.md` SHALL contain an English Overview section before Architecture, with no commands or code, covering purpose, users, workflow steps and technical highlights.

#### Scenario: Reading order
- **WHEN** a reader opens the README
- **THEN** Overview appears before Architecture

### Requirement: Current repository name
`Readme.md` SHALL NOT use `healthcare` as the repository name.

#### Scenario: Clone instructions
- **WHEN** a reader follows Quick start
- **THEN** the clone URL and directory use `careshift`
