"""Analytics & Reports API routes (Phase 4)."""

from fastapi import APIRouter, Depends

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.analytics import AnalyticsSummaryResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def get_analytics_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AnalyticsService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return AnalyticsService(
        user_repo=UserRepository(db),
        task_repo=TaskRepository(db),
        goal_repo=GoalRepository(db),
        chart_repo=ChartRepository(db),
        rec_repo=RecurrenceRepository(db),
    )


@router.get("/summary", response_model=AnalyticsSummaryResponse)
async def get_analytics_summary(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return await service.get_summary(current_user.id)
