"""AI Features API routes (Phase 5 — backend-only OpenAI with explicit approval gates)."""

from datetime import date
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.config import get_settings
from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.middleware.rate_limit import enforce_ai_rate_limit
from app.repositories.ai_repository import AIRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.ai import (
    AIStatusResponse,
    AccountabilityCheckInRequest,
    AccountabilityLogResponse,
    AssistantQueryRequest,
    AssistantQueryResponse,
    DailyPlanResponse,
    GenerateDailyPlanRequest,
    GoalBreakdownRequest,
    GoalBreakdownResponse,
    ParseTaskRequest,
    ParsedTaskSuggestion,
    RecoveryDecisionRequest,
    RecoveryPlanResponse,
    SaveDailyPlanDraftRequest,
)
from app.services.ai_service import AIService

router = APIRouter(prefix="/ai", tags=["AI Coach & Planner"])


def get_ai_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AIService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return AIService(
        ai_repo=AIRepository(db),
        task_repo=TaskRepository(db),
        goal_repo=GoalRepository(db),
        category_repo=CategoryRepository(db),
        user_repo=UserRepository(db),
        rec_repo=RecurrenceRepository(db),
    )


@router.get("/status", response_model=AIStatusResponse)
async def get_ai_status(service: AIService = Depends(get_ai_service)):
    return service.get_status()


@router.get("/daily-plan", response_model=Optional[DailyPlanResponse])
async def get_daily_plan(
    plan_date: Optional[date] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    return await service.get_daily_plan(current_user.id, plan_date)


@router.post("/daily-plan/generate", response_model=DailyPlanResponse)
async def generate_daily_plan(
    payload: GenerateDailyPlanRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    enforce_ai_rate_limit(current_user.id, get_settings().ai_daily_limit_per_user)
    return await service.generate_daily_plan(current_user.id, payload)


@router.put("/daily-plan/{plan_id}/draft", response_model=DailyPlanResponse)
async def save_daily_plan_draft(
    plan_id: UUID,
    payload: SaveDailyPlanDraftRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    return await service.save_daily_plan_draft(current_user.id, str(plan_id), payload)


@router.post("/daily-plan/{plan_id}/approve", response_model=DailyPlanResponse)
async def approve_daily_plan(
    plan_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    return await service.approve_daily_plan(current_user.id, str(plan_id))


@router.post("/parse-task", response_model=ParsedTaskSuggestion)
async def parse_task(
    payload: ParseTaskRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    enforce_ai_rate_limit(current_user.id, get_settings().ai_daily_limit_per_user)
    return await service.parse_task_nl(current_user.id, payload)


@router.post("/goal-breakdown", response_model=GoalBreakdownResponse)
async def goal_breakdown(
    payload: GoalBreakdownRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    enforce_ai_rate_limit(current_user.id, get_settings().ai_daily_limit_per_user)
    return await service.suggest_goal_breakdown(current_user.id, payload)


@router.get("/accountability", response_model=List[AccountabilityLogResponse])
async def list_accountability(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    return await service.list_accountability_history(current_user.id)


@router.post("/accountability/check-in", response_model=AccountabilityLogResponse)
async def accountability_check_in(
    payload: AccountabilityCheckInRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    enforce_ai_rate_limit(current_user.id, get_settings().ai_daily_limit_per_user)
    return await service.log_accountability_check_in(current_user.id, payload)


@router.post("/recovery/{recovery_id}/decide", response_model=RecoveryPlanResponse)
async def decide_recovery_plan(
    recovery_id: UUID,
    payload: RecoveryDecisionRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    return await service.decide_recovery_plan(current_user.id, str(recovery_id), payload)


@router.post("/assistant", response_model=AssistantQueryResponse)
async def ask_assistant(
    payload: AssistantQueryRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AIService = Depends(get_ai_service),
):
    enforce_ai_rate_limit(current_user.id, get_settings().ai_daily_limit_per_user)
    return await service.ask_assistant(current_user.id, payload)
