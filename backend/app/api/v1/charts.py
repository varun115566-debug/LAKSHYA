"""9×9 Mandala Life Chart API routes (Phase 3)."""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.category_repository import CategoryRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.chart import (
    ActionUpsertRequest,
    ChartCenterUpdateRequest,
    CreateTaskFromActionRequest,
    GoalChartResponse,
    SubgoalUpsertRequest,
)
from app.schemas.task import TaskResponse
from app.services.chart_service import ChartService

router = APIRouter(prefix="/charts", tags=["Life Charts"])


def get_chart_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> ChartService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return ChartService(
        chart_repo=ChartRepository(db),
        goal_repo=GoalRepository(db),
        category_repo=CategoryRepository(db),
        task_repo=TaskRepository(db),
    )


@router.get("/master", response_model=GoalChartResponse)
async def get_master_chart(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.get_or_create_master_chart(current_user.id)


@router.get("/goal/{goal_id}", response_model=GoalChartResponse)
async def get_goal_chart(
    goal_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.get_or_create_goal_chart(current_user.id, str(goal_id))


@router.patch("/{chart_id}", response_model=GoalChartResponse)
async def update_chart_center(
    chart_id: UUID,
    payload: ChartCenterUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.update_chart_center(current_user.id, str(chart_id), payload)


@router.put("/{chart_id}/subgoals/{position}", response_model=GoalChartResponse)
async def upsert_subgoal(
    chart_id: UUID,
    position: int,
    payload: SubgoalUpsertRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.upsert_subgoal(current_user.id, str(chart_id), position, payload)


@router.delete("/subgoals/{subgoal_id}", response_model=GoalChartResponse)
async def delete_subgoal(
    subgoal_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.delete_subgoal(current_user.id, str(subgoal_id))


@router.put("/subgoals/{subgoal_id}/actions/{position}", response_model=GoalChartResponse)
async def upsert_action(
    subgoal_id: UUID,
    position: int,
    payload: ActionUpsertRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.upsert_action(current_user.id, str(subgoal_id), position, payload)


@router.delete("/actions/{action_id}", response_model=GoalChartResponse)
async def delete_action(
    action_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.delete_action(current_user.id, str(action_id))


@router.post("/actions/{action_id}/create-task", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task_from_action(
    action_id: UUID,
    payload: CreateTaskFromActionRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ChartService = Depends(get_chart_service),
):
    return await service.create_task_from_action(current_user.id, str(action_id), payload)
