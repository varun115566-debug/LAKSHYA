"""Recurring actions & task occurrence API routes (Phase 4)."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.recurrence import (
    OccurrenceUpdateRequest,
    RecurrenceCreateRequest,
    RecurrenceRuleResponse,
    RecurrenceUpdateRequest,
    RecurringTaskSummary,
    TaskOccurrenceResponse,
)
from app.services.recurrence_service import RecurrenceService

router = APIRouter(prefix="/recurrence", tags=["Recurrence & Habits"])


def get_recurrence_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> RecurrenceService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return RecurrenceService(
        rec_repo=RecurrenceRepository(db),
        task_repo=TaskRepository(db),
        chart_repo=ChartRepository(db),
        goal_repo=GoalRepository(db),
        user_repo=UserRepository(db),
    )


@router.get("", response_model=List[RecurringTaskSummary])
async def list_recurring_tasks(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecurrenceService = Depends(get_recurrence_service),
):
    return await service.list_recurring_tasks(current_user.id)


@router.post("", response_model=RecurringTaskSummary, status_code=status.HTTP_201_CREATED)
async def create_recurrence(
    payload: RecurrenceCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecurrenceService = Depends(get_recurrence_service),
):
    return await service.create_recurrence(current_user.id, payload)


@router.patch("/rules/{rule_id}", response_model=RecurrenceRuleResponse)
async def update_recurrence_rule(
    rule_id: UUID,
    payload: RecurrenceUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecurrenceService = Depends(get_recurrence_service),
):
    return await service.update_recurrence_rule(current_user.id, str(rule_id), payload)


@router.patch("/occurrences/{occurrence_id}", response_model=TaskOccurrenceResponse)
async def update_occurrence(
    occurrence_id: UUID,
    payload: OccurrenceUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecurrenceService = Depends(get_recurrence_service),
):
    return await service.update_occurrence(current_user.id, str(occurrence_id), payload)
