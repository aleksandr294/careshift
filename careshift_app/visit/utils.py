"""Visit status lifecycle.

Allowed transitions::

    scheduled   -> in_progress | completed | canceled | missed
    in_progress -> completed | canceled
    completed, canceled, missed are final.
"""

from collections.abc import Iterable

from visit.constants import ALLOWED_TRANSITIONS
from visit.enums import VisitStatusChoices
from visit.exceptions import InvalidStatusTransition


def can_transition(current: str, new: str) -> bool:
    return new in ALLOWED_TRANSITIONS.get(current, frozenset())


def change_status(visit: object, new: str) -> None:
    """Set ``visit.status`` to ``new`` or raise ``InvalidStatusTransition``. Keeping the same status is a no-op."""
    if visit.status == new:
        return
    if not can_transition(visit.status, new):
        raise InvalidStatusTransition(visit.status, new)
    visit.status = new


def status_after_results(duty_ids: Iterable[int], done_duty_ids: Iterable[int]) -> str:
    """Return ``completed`` when the visit has duties and every one of them is done, otherwise ``in_progress``."""
    duty_ids = set(duty_ids)
    if duty_ids and duty_ids <= set(done_duty_ids):
        return VisitStatusChoices.COMPLETED
    return VisitStatusChoices.IN_PROGRESS
