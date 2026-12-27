import sqlalchemy as sa
from sqlalchemy.ext import asyncio as sa_asyncio

from components.core import repository
from components.duty import enums as duty_enums
from components.duty import models as duty_models
from components.user import models as user_models
from components.visit import enums as visit_enums
from components.visit import models as visit_models

OPEN_VISIT_STATUSES = (
    visit_enums.VisitStatusEnum.SCHEDULED.value,
    visit_enums.VisitStatusEnum.IN_PROGRESS.value,
)


def build_caregiver_progress_query(caregiver_id: int) -> sa.Select:
    """Remaining work of a caregiver.

    visit_count: caregiver's visits that are scheduled or in progress and not archived.
    duty_count: duties linked to those visits without a non-archived ``done`` result in that visit.
    """
    visit = visit_models.Visit
    visit_duty = visit_models.VisitDuty
    duty_result = duty_models.DutyResult

    open_visit = sa.and_(
        visit.caregiver_id == caregiver_id,
        visit.status.in_(OPEN_VISIT_STATUSES),
        visit.archived_stamp.is_(None),
    )

    visit_count = sa.select(sa.func.count(visit.id)).where(open_visit).scalar_subquery()

    done_result = (
        sa.select(duty_result.id)
        .where(
            duty_result.visit_id == visit_duty.visit_id,
            duty_result.duty_id == visit_duty.duty_id,
            duty_result.status == duty_enums.DutyResultStatusEnum.DONE.value,
            duty_result.archived_stamp.is_(None),
        )
        .exists()
    )
    duty_count = (
        sa.select(sa.func.count(visit_duty.id))
        .select_from(visit_duty)
        .join(visit, visit.id == visit_duty.visit_id)
        .where(open_visit, ~done_result)
        .scalar_subquery()
    )

    return sa.select(visit_count.label("visit_count"), duty_count.label("duty_count"))


class VisitRepository(repository.BaseRepository):
    @staticmethod
    def get() -> "VisitRepository":
        return VisitRepository(model=visit_models.Visit)

    async def get_analytics_by_caregiver(
        self,
        conn: sa_asyncio.AsyncSession,
        caregiver: user_models.User,
    ) -> dict:
        result = await conn.execute(build_caregiver_progress_query(caregiver.id))
        row = result.mappings().first()
        if row is None:
            return {"visit_count": 0, "duty_count": 0}
        return {"visit_count": row["visit_count"] or 0, "duty_count": row["duty_count"] or 0}
