from visit.enums import VisitStatusChoices

MAX_DUTIES = 5

ERROR_START_DATETIME = "The start date cannot be earlier than the current date."
ERROR_DUTY_COUNT = f"Service limit exceeded. Maximum {MAX_DUTIES}"

ERROR_PATIENT = "The user must be a patient"

DUTIES_NOT_FOUND = "Duties do not belong to visit: {}"
DUPLICATE_DUTIES = "Duplicate duties in request"
RESULTS_CLOSED = "Duty results cannot be recorded for a visit with status '{}'."

# Allowed visit status transitions. Completed, canceled and missed are final.
ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    VisitStatusChoices.SCHEDULED: frozenset(
        {
            VisitStatusChoices.IN_PROGRESS,
            VisitStatusChoices.COMPLETED,
            VisitStatusChoices.CANCELED,
            VisitStatusChoices.MISSED,
        }
    ),
    VisitStatusChoices.IN_PROGRESS: frozenset({VisitStatusChoices.COMPLETED, VisitStatusChoices.CANCELED}),
    VisitStatusChoices.COMPLETED: frozenset(),
    VisitStatusChoices.CANCELED: frozenset(),
    VisitStatusChoices.MISSED: frozenset(),
}

# Duty results can be recorded only while the visit is in one of these statuses.
RESULTS_OPEN_STATUSES = frozenset({VisitStatusChoices.SCHEDULED, VisitStatusChoices.IN_PROGRESS})
