"""Goals API routes (Phase 3)."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.category_repository import CategoryRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.schemas.goal import (
    GoalCreateRequest,
    GoalListResponse,
    GoalResponse,
    GoalStatus,
    GoalUpdateRequest,
)
from app.services.goal_service import GoalService

router = APIRouter(prefix="/goals", tags=["Goals"])


def get_goal_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> GoalService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return GoalService(
        repo=GoalRepository(db),
        category_repo=CategoryRepository(db),
        chart_repo=ChartRepository(db),
    )


@router.get("", response_model=GoalListResponse)
async def list_goals(
    status_filter: Optional[GoalStatus] = Query(default=None, alias="status"),
    category_id: Optional[UUID] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
):
    return await service.list_goals(
        user_id=current_user.id,
        status_filter=status_filter,
        category_id=str(category_id) if category_id else None,
    )


@router.get("/{goal_id}", response_model=GoalResponse)
async def get_goal(
    goal_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
):
    return await service.get_goal(current_user.id, str(goal_id))


@router.post("", response_model=GoalResponse, status_code=status.HTTP_201_CREATED)
async def create_goal(
    payload: GoalCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
):
    return await service.create_goal(current_user.id, payload)


@router.patch("/{goal_id}", response_model=GoalResponse)
async def update_goal(
    goal_id: UUID,
    payload: GoalUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
):
    return await service.update_goal(current_user.id, str(goal_id), payload)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_goal(
    goal_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: GoalService = Depends(get_goal_service),
):
    await service.delete_goal(current_user.id, str(goal_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
