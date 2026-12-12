import fastapi
from sqlalchemy.ext import asyncio as sa_asyncio

from api import utils
from components.core import database
from components.duty import enums as duty_enums
from components.user import enums as user_enums
from components.user import models as user_models
from components.visit import (
    enums as visit_enums,
)
from components.visit import (
    repository as visit_repository,
)
from components.visit import (
    schemas as visit_schemas,
)

router = fastapi.APIRouter(prefix="/caregivers", tags=["visits"])


@router.get("/progress", response_model=visit_schemas.CaregiverAnalytics)
async def get_caregiver_progress(
    current_user: user_models.User = fastapi.Depends(
        utils.require_role(
            user_enums.UserRoleEnums.CAREGIVER.value,
        )
    ),
    conn: sa_asyncio.AsyncSession = fastapi.Depends(database.get_session),
    visit_repo: visit_repository.VisitRepository = fastapi.Depends(visit_repository.VisitRepository.get),
) -> visit_schemas.CaregiverAnalytics:
    analytics = await visit_repo.get_analytics_by_caregiver(
        conn=conn,
        caregiver=current_user,
        status_visits=visit_enums.VisitStatusEnum.COMPLETED,
        status_duties=duty_enums.DutyResultStatusEnum.DONE,
    )

    return analytics
